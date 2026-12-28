#!/usr/bin/env python3
"""Regression tests for narration WebVTT sentence, alignment, offset, and escaping rules."""
from __future__ import annotations

import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import make_narration_vtt as vtt

from make_narration_vtt import (
    Fragment,
    ParagraphPlan,
    alignment_rate,
    diagnose_timeline,
    drop_unspoken_greek,
    escape_cue,
    extract_written_units,
    parse_vtt,
    render_vtt,
    split_sentences,
    strip_written,
    structural_check,
    tokens,
    manifest_session_plan,
    map_sentence_tokens_to_word_times,
)


class SentenceSplitTests(unittest.TestCase):
    def test_numbered_list_labels_stay_with_their_written_sentence(self):
        text = '1. Answer the serpent. Return to prayer. 2. Come out of hiding. Seek confession.'
        self.assertEqual(split_sentences(text), [
            '1. Answer the serpent.', 'Return to prayer.',
            '2. Come out of hiding.', 'Seek confession.',
        ])

    def test_opening_ellipsis_of_a_quotation_stays_with_its_sentence(self):
        text = 'Genesis 6:9 says "... Noah was a righteous man, perfect in his generation." He was perfect. "... Noah walked with God." Amen.'
        parts = split_sentences(text)
        self.assertEqual(parts, ['Genesis 6:9 says "... Noah was a righteous man, perfect in his generation."', 'He was perfect.', '"... Noah walked with God."', 'Amen.'])
        self.assertEqual(split_sentences('"... Noah was righteous. He walked.'), ['"... Noah was righteous.', 'He walked.'])
        self.assertTrue(all(any(ch.isalnum() for ch in part) for part in parts))

    def test_list_label_after_a_closing_quote_stays_with_its_sentence(self):
        text = '2. Move down. Say, “and of the Son.” 3. Touch your left shoulder. Begin the phrase “and of the Holy Spirit.” 4. Move to your right shoulder. Finish.'
        self.assertEqual(split_sentences(text), [
            '2. Move down.', 'Say, “and of the Son.”', '3. Touch your left shoulder.',
            'Begin the phrase “and of the Holy Spirit.”', '4. Move to your right shoulder.', 'Finish.',
        ])

    def test_integer_sentence_ending_is_not_a_list_label(self):
        self.assertEqual(split_sentences('Read chapter 2. Adam listens.'), ['Read chapter 2.', 'Adam listens.'])

    def test_abbreviations_and_verse_references_stay_intact(self):
        text = (
            "St. Athanasius, cf. John 1:14, reads v. 14 and vv. 15-17, "
            "e.g. the prologue, i.e. the eternal Word, without dividing the Son."
        )
        self.assertEqual(split_sentences(text), [text])

    def test_sts_abbreviation_keeps_the_names_and_sentence_together(self):
        text = "Sts. Behnam and Sarah were martyred. The Coptic Church remembers them."
        self.assertEqual(
            split_sentences(text),
            ["Sts. Behnam and Sarah were martyred.", "The Coptic Church remembers them."],
        )

    def test_real_sentence_boundary_after_a_verse_reference(self):
        text = "Read John 1:14. Then stop."
        self.assertEqual(split_sentences(text), ["Read John 1:14.", "Then stop."])

    def test_cross_chapter_reference_is_not_a_boundary(self):
        text = "Augustine reads John 7:53-8:11 and John 20:30-31; 21:24-25 as one pastoral center."
        self.assertEqual(split_sentences(text), [text])

    def test_quotation_period_ends_the_sentence_but_internal_quotes_do_not(self):
        quoted = 'Thomas confesses, “My Lord and my God.” Peter is restored.'
        self.assertEqual(
            split_sentences(quoted),
            ['Thomas confesses, “My Lord and my God.”', "Peter is restored."],
        )
        internal = 'Nicodemus hears birth “from above” and thinks of a second physical birth.'
        self.assertEqual(split_sentences(internal), [internal])

    def test_heading_is_not_split_by_the_extractor(self):
        markdown = "# John: That You May Believe and Have Life\n\nSt. Athanasius reads John 1:14. He keeps the confession.\n"
        units = extract_written_units(markdown)
        self.assertEqual(units[0]["sentences"], ["John: That You May Believe and Have Life"])
        self.assertEqual(units[1]["sentences"][0], "St. Athanasius reads John 1:14.")

    def test_scripture_blockquote_verses_become_individual_written_sentences(self):
        markdown = (
            "Opening.\n\n## Word (John 1:1-2)\n\n"
            "> <sup>1</sup> In the beginning was the Word.\n>\n"
            "> <sup>2</sup> He was with God. He was God.\n\nAfterward.\n"
        )
        units = extract_written_units(markdown)
        self.assertEqual([u['kind'] for u in units],
                         ['paragraph', 'heading', 'scripture', 'scripture', 'paragraph'])
        self.assertEqual(units[2]['sentences'], ['In the beginning was the Word.'])
        self.assertEqual(units[3]['sentences'], ['He was with God.', 'He was God.'])
        self.assertNotIn('>', ' '.join(s for u in units for s in u['sentences']))


class AlignmentTests(unittest.TestCase):
    def test_meaningful_leading_conjunction_survives_written_cleanup(self):
        for text in ("and have put on the new man", "**and** have put on the new man",
                     "<em>and</em> have put on the new man", "and\t have put on the new man"):
            with self.subTest(text=text):
                self.assertEqual(strip_written(text), "and have put on the new man")

    def test_greek_removal_does_not_remove_english_conjunction(self):
        self.assertEqual(strip_written("λόγος and the Word remains."), "and the Word remains.")
        self.assertEqual(strip_written("and λόγος (Logos, Word) remains."), "and Logos, Word remains.")
        self.assertEqual(strip_written("  ἀγάπη and ἀγαπάω (agapē, agapaō, love)"),
                         "agapē, agapaō, love")

    def test_colossians_retained_verse_keeps_initial_and(self):
        text = "and have put on the new man who is renewed in knowledge according to the image of Him who created him,"
        self.assertEqual(extract_written_units("> " + text),
                         [{"kind": "scripture", "text": text, "sentences": [text]}])

    def test_verse_spoken_form_and_saint_are_insertions(self):
        self.assertEqual(alignment_rate(tokens("John 1:14"), tokens("John 1 verse 14")), 1.0)
        self.assertEqual(alignment_rate(tokens("St. Athanasius"), tokens("Saint Athanasius")), 1.0)
        self.assertEqual(alignment_rate(tokens("Sts. Behnam"), tokens("Saints Behnam")), 1.0)

    def test_dropped_greek_aligns_to_the_romanized_speech(self):
        written = strip_written("**λόγος (*Logos*, Word):** The Prologue names the Son.")
        self.assertNotIn("λόγος", written)
        self.assertTrue(written.startswith("Logos, Word:"))
        spoken = "Logos, Word. The Prologue names the Son."
        self.assertEqual(alignment_rate(tokens(written), tokens(spoken)), 1.0)

    def test_genealogy_name_variants_keep_word_anchored_timing_at_78_percent(self):
        sentence = "And to Enoch was born Gaidad; and Gaidad begot Maleleel; and Maleleel begot Mathusala; and Mathusala begot Lamech."
        recognized = "And to Enoch was born Gaidad, and Gaidad begot Maleliel, and Maleliel begot Methuselah, and Methuselah begot Lamech."
        words = [
            {"word": word, "start": index * 0.5, "end": index * 0.5 + 0.3}
            for index, word in enumerate(recognized.split())
        ]
        times, rate, fallback = vtt.times_from_alignment([sentence], words, 0.0, 9.0)
        self.assertAlmostEqual(rate, 0.7778, places=3)
        self.assertFalse(fallback)
        self.assertAlmostEqual(times[0][0], 0.0)
        self.assertAlmostEqual(times[0][1], words[-1]["end"])
        diagnostic = vtt.sentence_anchor_report([sentence], words)
        self.assertEqual(diagnostic["early_word_anchored_count"], 1)
        self.assertEqual(diagnostic["late_word_anchored_count"], 0)
        self.assertEqual(diagnostic["estimated_or_interpolated_count"], 0)
        self.assertEqual(diagnostic["sentences"][0]["first_anchor_token_offset"], 0)

    def test_unmatched_sentence_is_reported_as_estimated_not_word_anchored(self):
        diagnostic = vtt.sentence_anchor_report(
            ["The recognized phrase is here.", "No matching words in this sentence."],
            [{"word": "The", "start": 0.0, "end": 0.1}, {"word": "recognized", "start": 0.1, "end": 0.2},
             {"word": "phrase", "start": 0.2, "end": 0.3}, {"word": "is", "start": 0.3, "end": 0.4},
             {"word": "here", "start": 0.4, "end": 0.5}],
        )
        self.assertEqual(diagnostic["early_word_anchored_count"], 1)
        self.assertEqual(diagnostic["late_word_anchored_count"], 0)
        self.assertEqual(diagnostic["estimated_or_interpolated_count"], 1)
        self.assertEqual(diagnostic["sentences"][1]["start_status"], "estimated_or_interpolated")
        self.assertIsNone(diagnostic["sentences"][1]["first_anchor_seconds"])
        late = vtt.sentence_anchor_report(
            ["The recognized phrase is here today."],
            [{"word": "here", "start": 0.0, "end": 0.1}, {"word": "today", "start": 0.1, "end": 0.2}],
        )
        self.assertEqual(late["late_word_anchored_count"], 1)
        self.assertEqual(late["sentences"][0]["start_status"], "late_word_anchor")

    def test_assign_cues_returns_per_sentence_anchor_evidence(self):
        sentences = ["The first sentence is recognized.", "This second sentence has no matching words."]
        unit = {"sentences": sentences}
        window = vtt.Window(index=0, start=12.0, end=16.0, audio_pieces=[("fake.wav", 4.0)])
        words = [
            {"word": "The", "start": 0.0, "end": 0.1},
            {"word": "first", "start": 0.1, "end": 0.2},
            {"word": "sentence", "start": 0.2, "end": 0.3},
            {"word": "is", "start": 0.3, "end": 0.4},
            {"word": "recognized", "start": 0.4, "end": 0.5},
        ]
        with patch.object(vtt, "window_audio", return_value=Path("window.wav")), patch.object(vtt, "transcribe_file", return_value=words):
            cues, flagged, quality = vtt.assign_cues([unit], [window], object(), Path("."), None)
        self.assertEqual(len(cues), 2)
        self.assertEqual(quality[0]["window_index"], 0)
        self.assertEqual(quality[0]["early_word_anchored_count"], 1)
        self.assertEqual(quality[0]["estimated_or_interpolated_count"], 1)
        self.assertEqual(quality[0]["sentences"][1]["start_status"], "estimated_or_interpolated")

    def test_alignment_below_timing_floor_still_flags_fallback(self):
        sentence = "First second third fourth fifth sixth seventh eighth ninth tenth."
        words = [{"word": "first", "start": 0.0, "end": 0.2}, {"word": "second", "start": 0.3, "end": 0.5}]
        times, rate, fallback = vtt.times_from_alignment([sentence], words, 0.0, 5.0)
        self.assertLess(rate, vtt.TIMING_ALIGNMENT_MIN)
        self.assertTrue(fallback)
        self.assertEqual(times, vtt.character_slices([sentence], 0.0, 5.0))

    def test_paired_greek_and_is_dropped_not_rewritten(self):
        raw = "**ἀγάπη and ἀγαπάω (*agapē*, *agapaō*, love):** Love receives its shape."
        written = strip_written(raw)
        self.assertEqual(written, "agapē, agapaō, love: Love receives its shape.")
        self.assertEqual(drop_unspoken_greek("ἀγάπη and ἀγαπάω (agapē, agapaō, love)"), "agapē, agapaō, love")


class TimelineTests(unittest.TestCase):
    def probe(self, path: Path) -> float:
        return {"a.mp3": 10.0, "b.mp3": 4.0, "c.mp3": 3.0, "d.mp3": 2.0}[path.name]

    def test_dry_offset_is_zero(self):
        paragraphs = [ParagraphPlan([Fragment("a.mp3")])]
        result = diagnose_timeline(0.0, paragraphs, 10.0, self.probe)
        self.assertEqual(result["diagnosis"], "assembly_as_recorded")
        self.assertEqual(result["windows"][0].start, 0.0)
        self.assertEqual(result["windows"][0].end, 10.0)

    def test_two_second_preroll(self):
        paragraphs = [ParagraphPlan([Fragment("a.mp3")])]
        result = diagnose_timeline(2.0, paragraphs, 12.0, self.probe)
        self.assertEqual(result["windows"][0].start, 2.0)
        self.assertEqual(result["windows"][0].end, 12.0)
        self.assertFalse(result["whole_file"])

    def test_intro_offset(self):
        paragraphs = [ParagraphPlan([Fragment("a.mp3")], pause_after_seconds=0.0)]
        result = diagnose_timeline(5.5, paragraphs, 15.5, self.probe)
        self.assertEqual(result["windows"][0].start, 5.5)
        self.assertEqual(result["windows"][0].end, 15.5)

    def test_multi_chunk_paragraph_includes_intra_pause_and_excludes_paragraph_pause(self):
        paragraphs = [
            ParagraphPlan(
                [Fragment("b.mp3", pause_after_seconds=0.5), Fragment("c.mp3")],
                pause_after_seconds=1.0,
            ),
            ParagraphPlan([Fragment("d.mp3")]),
        ]
        result = diagnose_timeline(2.0, paragraphs, 12.5, self.probe)
        self.assertEqual(result["diagnosis"], "assembly_as_recorded")
        self.assertEqual(result["windows"][0].start, 2.0)
        self.assertEqual(result["windows"][0].end, 9.5)
        self.assertEqual(result["windows"][1].start, 10.5)
        self.assertEqual(result["windows"][1].end, 12.5)

    def test_tempo_scales_probed_duration(self):
        paragraphs = [ParagraphPlan([Fragment("a.mp3", tempo=1.25)])]
        result = diagnose_timeline(2.0, paragraphs, 10.0, self.probe)
        self.assertEqual(result["windows"][0].start, 2.0)
        self.assertEqual(result["windows"][0].end, 10.0)

    def test_planned_pauses_missing_from_audio_are_dropped(self):
        paragraphs = [
            ParagraphPlan([Fragment("b.mp3")], pause_after_seconds=1.0),
            ParagraphPlan([Fragment("c.mp3")]),
        ]
        result = diagnose_timeline(0.0, paragraphs, 7.0, self.probe)
        self.assertEqual(result["diagnosis"], "planned_pauses_not_in_audio")
        self.assertEqual(result["windows"][0].end, 4.0)
        self.assertEqual(result["windows"][1].start, 4.0)
        self.assertEqual(result["dropped_pause_seconds"], 1.0)

    def test_unreconstructable_timeline_falls_back_to_the_whole_file(self):
        paragraphs = [ParagraphPlan([Fragment("a.mp3")])]
        result = diagnose_timeline(0.0, paragraphs, 40.0, self.probe)
        self.assertEqual(result["diagnosis"], "whole_file_fallback")
        self.assertTrue(result["whole_file"])
        self.assertEqual(result["windows"][0].start, 0.0)
        self.assertEqual(result["windows"][0].end, 40.0)


class ManifestModeTests(unittest.TestCase):
    def test_manifest_session_plan_requires_complete_matching_status(self):
        manifest = {
            "sessions": [{"session": 1, "file": "John 1.md"}],
            "segments": [
                {"session": 1, "order": 1, "text": "First sentence."},
                {"session": 1, "order": 2, "text": "Second sentence."},
            ],
        }
        status = {
            "status": "ready",
            "manifest": "production-manifest.json",
            "results": [
                {"session": 1, "order": 1, "text_hash": "x", "audio": {"status": "generated", "sha256": "a" * 64}},
                {"session": 1, "order": 2, "text_hash": "y", "audio": {"status": "cached", "sha256": "b" * 64}},
            ],
        }
        plan = manifest_session_plan(manifest, status, 1)
        self.assertEqual([item["order"] for item in plan], [1, 2])
        status["results"].pop()
        with self.assertRaisesRegex(ValueError, "status orders"):
            manifest_session_plan(manifest, status, 1)

    def test_global_source_to_manifest_to_asr_mapping_keeps_written_text(self):
        source_sentences = ["The Logos became flesh.", "Heading: The Word.", "Last sentence."]
        staged = ["The Logos became flesh.", "Heading: The Word.", "Last sentence."]
        words = [
            {"word": "The", "start": 0.0, "end": 0.1},
            {"word": "Logos", "start": 0.1, "end": 0.2},
            {"word": "became", "start": 0.2, "end": 0.3},
            {"word": "flesh", "start": 0.3, "end": 0.4},
            {"word": "Heading", "start": 0.5, "end": 0.6},
            {"word": "The", "start": 0.6, "end": 0.7},
            {"word": "Word", "start": 0.7, "end": 0.8},
            {"word": "Last", "start": 0.9, "end": 1.0},
            {"word": "sentence", "start": 1.0, "end": 1.1},
        ]
        cues, report = map_sentence_tokens_to_word_times(source_sentences, staged, words)
        self.assertEqual([cue["text"] for cue in cues], source_sentences)
        self.assertEqual([round(cue["start"], 1) for cue in cues], [0.0, 0.5, 0.9])
        self.assertEqual(report["source_to_manifest_alignment"], 1.0)
        self.assertEqual(report["manifest_to_asr_alignment"], 1.0)

    def test_mapping_fails_closed_when_asr_coverage_is_insufficient(self):
        words = [{"word": "First", "start": 0.0, "end": 0.1}, {"word": "sentence", "start": 0.1, "end": 0.2}]
        with self.assertRaisesRegex(ValueError, "manifest-to-ASR alignment"):
            map_sentence_tokens_to_word_times(
                ["First sentence.", "Missing sentence."],
                ["First sentence.", "Missing sentence."], words,
            )


class AudioImmutabilityTests(unittest.TestCase):
    def test_verified_vtt_write_preserves_audio_bytes_and_updates_only_vtt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            audio = root / 'final.mp3'
            audio.write_bytes(b'unchanged final audio')
            before = audio.read_bytes()
            old_hash = hashlib.sha256(before).hexdigest()
            output = root / 'final.vtt'
            output.write_text('old transcript\n')
            content = 'WEBVTT\n\nNOTE\naudio-sha256 ' + old_hash + '\n'
            result = vtt.write_verified_vtt(output, audio, old_hash, content)
            self.assertEqual(audio.read_bytes(), before)
            self.assertEqual(output.read_text(), content)
            self.assertEqual(result, hashlib.sha256(content.encode()).hexdigest())
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['final.mp3', 'final.vtt'])

    def test_mp3_change_after_vtt_staging_preserves_previous_transcript(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            audio = root / 'final.mp3'
            audio.write_bytes(b'old audio')
            output = root / 'final.vtt'
            output.write_text('old transcript\n')
            old_hash = vtt.sha256_file(audio)
            real_sha = vtt.sha256_file
            calls = 0

            def change_after_staging(path):
                nonlocal calls
                calls += 1
                if calls == 2:
                    audio.write_bytes(b'new audio')
                return real_sha(path)

            with patch.object(vtt, 'sha256_file', side_effect=change_after_staging):
                with self.assertRaisesRegex(RuntimeError, 'final MP3 changed'):
                    vtt.write_verified_vtt(output, audio, old_hash, 'WEBVTT\n')
            self.assertEqual(output.read_text(), 'old transcript\n')
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['final.mp3', 'final.vtt'])

    def test_vtt_output_cannot_alias_the_audio_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'note.md'
            source.write_text('A word.\n')
            audio = root / 'final.mp3'
            audio.write_bytes(b'original audio')
            assembly = root / 'assembly.json'
            assembly.write_text(json.dumps({'paragraphs': [
                {'fragments': [{'path': str(audio)}]},
            ]}))
            with patch.object(vtt, 'ffprobe_duration', return_value=1.0):
                with self.assertRaisesRegex(ValueError, 'output must be a separate .vtt'):
                    vtt.build(source, audio, assembly, audio, None, None, None, 'fake', True)
            self.assertEqual(audio.read_bytes(), b'original audio')

    def test_manifest_audio_change_during_alignment_never_writes_vtt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'note.md'
            source.write_text('A word.\n')
            audio = root / 'final.mp3'
            audio.write_bytes(b'original audio')
            manifest = root / 'manifest.json'
            manifest.write_text(json.dumps({
                'sessions': [{'session': 1, 'file': 'note.md'}],
                'segments': [{'session': 1, 'order': 1, 'text': 'A word.'}],
            }))
            status = root / 'status.json'
            status.write_text(json.dumps({
                'status': 'ready', 'results': [{'session': 1, 'order': 1,
                'audio': {'status': 'generated', 'sha256': 'a' * 64}}],
            }))
            output = root / 'final.vtt'
            output.write_text('existing published transcript\n')
            writes = []
            original_write = Path.write_bytes

            def track_write(path, content):
                if path == output:
                    writes.append(content)
                return original_write(path, content)

            def change_audio(*args):
                audio.write_bytes(b'changed audio')
                return {'passed': True, 'overlap': 1.0}

            with patch.object(Path, 'write_bytes', track_write), \
                 patch.object(vtt, 'ffprobe_duration', return_value=1.0), \
                 patch.object(vtt, 'load_whisper', return_value=(object(), 'fake')), \
                 patch.object(vtt, 'transcribe_file', return_value=[
                     {'word': 'A', 'start': 0.0, 'end': 0.5},
                     {'word': 'word', 'start': 0.5, 'end': 1.0},
                 ]), patch.object(vtt, 'spot_check', side_effect=change_audio):
                with self.assertRaisesRegex(RuntimeError, 'final MP3 changed'):
                    vtt.build_manifest(source, audio, manifest, status, 1, output, None, None, 'fake')
            self.assertEqual(writes, [], 'a changed MP3 must be rejected before any VTT write')
            self.assertEqual(output.read_text(), 'existing published transcript\n')

    def test_assembly_audio_change_during_spot_check_never_writes_vtt_or_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'note.md'
            source.write_text('A word.\n')
            audio = root / 'final.mp3'
            audio.write_bytes(b'original audio')
            assembly = root / 'assembly.json'
            assembly.write_text(json.dumps({'paragraphs': [
                {'fragments': [{'path': str(audio)}]},
            ]}))
            metadata = root / 'metadata.json'
            metadata.write_text('{"original": true}\n')
            output = root / 'final.vtt'
            writes = []
            original_write = Path.write_bytes

            def track_write(path, content):
                if path == output:
                    writes.append(content)
                return original_write(path, content)

            def change_audio(*args):
                audio.write_bytes(b'changed audio')
                return {'passed': True, 'overlap': 1.0}

            cue = {'index': 1, 'text': 'A word.', 'start': 0.0, 'end': 1.0,
                   'window_start': 0.0, 'window_end': 1.0}
            with patch.object(Path, 'write_bytes', track_write), \
                 patch.object(vtt, 'ffprobe_duration', return_value=1.0), \
                 patch.object(vtt, 'load_whisper', return_value=(object(), 'fake')), \
                 patch.object(vtt, 'assign_cues', return_value=([cue], [], [])), \
                 patch.object(vtt, 'spot_check', side_effect=change_audio):
                with self.assertRaisesRegex(RuntimeError, 'final MP3 changed'):
                    vtt.build(source, audio, assembly, output, metadata, None, None, 'fake', False)
            self.assertEqual(writes, [], 'a changed MP3 must be rejected before any VTT write')
            self.assertFalse(output.exists())
            self.assertEqual(metadata.read_text(), '{"original": true}\n')


class EscapingTests(unittest.TestCase):
    def test_ampersand_and_angles_are_escaped_and_cues_round_trip(self):
        self.assertEqual(escape_cue("A & B <C>"), "A &amp; B &lt;C&gt;")
        cues = [{
            "index": 1,
            "start": 0.0,
            "end": 1.25,
            "text": "A & B <C>",
        }]
        text = render_vtt(cues, "a" * 64, "b" * 64, 1.25)
        self.assertNotIn("\r", text)
        self.assertIn("A &amp; B &lt;C&gt;", text)
        parsed = parse_vtt(text)
        self.assertEqual(parsed[0]["text"], "A & B <C>")
        structural_check(text, ["A & B <C>"], "a" * 64, 1.25)

    def test_html_visual_source_caption_is_omitted(self):
        markdown = "A spoken sentence.\n\n<small><em>Source: visual credit https://example.org/image</em></small>\n\nAnother spoken sentence.\n"
        self.assertEqual([unit["text"] for unit in extract_written_units(markdown)], ["A spoken sentence.", "Another spoken sentence."])

    def test_sources_heading_and_table_are_omitted(self):
        markdown = "\n".join([
            "---",
            "title: Example",
            "---",
            "# Title",
            "",
            "Keep this sentence.",
            "",
            "| Sequence | Studies |",
            "|---|---|",
            "| One | 1 |",
            "",
            "## Teaching Notes",
            "",
            "Do not speak these notes.",
            "",
            "## Sources and further reading",
            "",
            "Do not speak this.",
        ])
        units = extract_written_units(markdown)
        self.assertEqual([unit["text"] for unit in units], ["Title", "Keep this sentence."])


def _levels(total_seconds, bursts, hop=0.01):
    """Synthetic dBFS levels: digital silence except the given (start, end) bursts."""
    frames = int(round(total_seconds / hop))
    levels = [-180.0] * frames
    for start, end in bursts:
        for frame in range(int(round(start / hop)), min(frames, int(round(end / hop)))):
            levels[frame] = -20.0
    return levels


def _cue(index, start, end):
    return {"index": index, "text": f"cue {index}", "start": start, "end": end}


class OnsetRefinementTests(unittest.TestCase):
    def test_start_in_silence_moves_forward_to_the_next_burst(self):
        cues = [_cue(1, 0.3, 2.0)]
        moved, moves = vtt.refine_starts_to_onsets(cues, _levels(3.0, [(1.0, 2.0)]))
        self.assertAlmostEqual(moved[0]["start"], 0.96, places=3)
        self.assertEqual(moved[0]["end"], 2.0)
        self.assertEqual(moves[0]["cue"], 1)

    def test_start_inside_previous_sentence_decay_skips_to_the_next_burst(self):
        # previous cue ends at 1.0 but its sound decays to 1.2; the next sentence is spoken from 2.0
        levels = _levels(4.0, [(0.2, 1.2), (2.0, 3.0)])
        cues = [_cue(1, 0.2, 1.0), _cue(2, 1.0, 3.0)]
        moved, _ = vtt.refine_starts_to_onsets(cues, levels)
        self.assertAlmostEqual(moved[1]["start"], 1.96, places=3)
        self.assertEqual(moved[0]["start"], 0.2)

    def test_continuous_speech_is_never_touched(self):
        levels = _levels(6.0, [(0.0, 5.0)])
        cues = [_cue(1, 0.0, 1.9), _cue(2, 2.0, 4.5)]
        moved, moves = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[0, 2])
        self.assertEqual([c["start"] for c in moved], [0.0, 2.0])
        self.assertEqual(moves, [])

    def test_backward_move_requires_evidence_that_leading_words_were_not_recognized(self):
        levels = _levels(4.0, [(1.0, 3.0)])
        cues = [_cue(1, 1.6, 3.0)]
        with_offset, moves = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[1])
        self.assertAlmostEqual(with_offset[0]["start"], 0.96, places=3)
        self.assertIn("unrecognized", moves[0]["reason"])
        for offsets in ([0], None):
            unchanged, _ = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=offsets)
            self.assertEqual(unchanged[0]["start"], 1.6)

    def test_backward_move_never_crosses_the_previous_cue(self):
        levels = _levels(5.0, [(1.0, 4.0)])
        cues = [_cue(1, 1.0, 2.0), _cue(2, 2.5, 4.0)]
        moved, _ = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[0, 3])
        self.assertGreaterEqual(moved[1]["start"], moved[0]["end"])

    def test_onset_beyond_the_forward_limit_is_ignored(self):
        cues = [_cue(1, 0.0, 9.0)]
        moved, moves = vtt.refine_starts_to_onsets(cues, _levels(10.0, [(5.0, 9.0)]), max_forward=2.5)
        self.assertEqual(moved[0]["start"], 0.0)
        self.assertEqual(moves, [])

    def test_inputs_are_not_mutated_and_ends_text_order_are_preserved(self):
        cues = [_cue(1, 0.3, 2.0), _cue(2, 2.2, 4.0)]
        snapshot = json.loads(json.dumps(cues))
        moved, _ = vtt.refine_starts_to_onsets(cues, _levels(5.0, [(1.0, 2.0), (3.0, 4.0)]))
        self.assertEqual(cues, snapshot)
        self.assertEqual([c["end"] for c in moved], [2.0, 4.0])
        self.assertEqual([c["text"] for c in moved], ["cue 1", "cue 2"])
        self.assertLessEqual(moved[0]["end"], moved[1]["start"])

    def test_short_gaps_inside_a_burst_do_not_split_it(self):
        levels = _levels(4.0, [(1.0, 1.5), (1.53, 3.0)])           # 30 ms closure inside one word
        moved, _ = vtt.refine_starts_to_onsets([_cue(1, 0.2, 3.0)], levels)
        self.assertAlmostEqual(moved[0]["start"], 0.96, places=3)

    def test_inter_word_dip_does_not_hide_a_late_anchored_start(self):
        # "Deuteronomy" 1.0-1.5, a 90 ms dip, then "8 verse 3" 1.59-3.0; the cue start sits in the dip at 1.55 because only "8" was recognized
        levels = _levels(4.0, [(0.0, 0.5), (1.0, 1.5), (1.59, 3.0)])
        cues = [_cue(1, 0.0, 0.5), _cue(2, 1.55, 3.0)]
        moved, moves = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[0, 1])
        self.assertAlmostEqual(moved[1]["start"], 0.96, places=3)
        self.assertIn("unrecognized", moves[0]["reason"])

    def test_backward_limit_grows_with_the_number_of_unrecognized_leading_words(self):
        levels = _levels(5.0, [(0.0, 0.5), (2.0, 4.0)])
        cues = [_cue(1, 0.0, 0.5), _cue(2, 3.6, 4.0)]              # burst began 1.6 s before the anchored start
        near, _ = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[0, 1])
        self.assertEqual(near[1]["start"], 3.6)                      # one unrecognized word cannot explain 1.6 s
        far, moves = vtt.refine_starts_to_onsets(cues, levels, first_anchor_offsets=[0, 4])
        self.assertAlmostEqual(far[1]["start"], 1.96, places=3)      # four can
        self.assertEqual(len(moves), 1)

    def test_burst_of_dropped_speech_before_the_first_anchor_is_claimed(self):
        # cue 1 speaks 0.0-1.0; cue 2's sentence starts with "For this purpose, then," spoken 2.0-3.2 (the recognizer dropped it) and its first
        # recognized word "the" is stretched to 3.5 after a 0.3 s comma pause; the previous cue ends at 1.0
        levels = _levels(6.0, [(0.0, 1.0), (2.0, 3.2), (3.5, 5.0)])
        cues = [_cue(1, 0.0, 1.0), _cue(2, 3.4, 5.0)]
        words = [{"word": " Hello", "start": 0.1, "end": 0.9}, {"word": " the", "start": 3.5, "end": 3.7}]
        moved, moves = vtt.refine_starts_to_onsets(cues, levels, words=words)
        self.assertAlmostEqual(moved[1]["start"], 1.96, places=3)
        self.assertIn("dropped speech", moves[0]["reason"])

    def test_burst_with_recognized_words_is_unwritten_speech_and_is_not_claimed(self):
        levels = _levels(6.0, [(0.0, 1.0), (2.0, 3.2), (3.5, 5.0)])
        cues = [_cue(1, 0.0, 1.0), _cue(2, 3.5, 5.0)]
        words = [{"word": " Hello", "start": 0.1, "end": 0.9}, {"word": " welcome", "start": 2.2, "end": 2.8}, {"word": " the", "start": 3.5, "end": 3.7}]
        moved, _ = vtt.refine_starts_to_onsets(cues, levels, words=words)
        self.assertEqual(moved[1]["start"], 3.5)

    def test_claiming_is_off_without_words_and_needs_a_sentence_pause_and_a_real_burst(self):
        cues = [_cue(1, 0.0, 1.0), _cue(2, 3.5, 5.0)]
        words = [{"word": " Hello", "start": 0.1, "end": 0.9}, {"word": " the", "start": 3.5, "end": 3.7}]
        base = _levels(6.0, [(0.0, 1.0), (2.0, 3.2), (3.5, 5.0)])
        self.assertEqual(vtt.refine_starts_to_onsets(cues, base)[0][1]["start"], 3.5)                       # no words: rule disabled
        short_pause = _levels(6.0, [(0.0, 1.0), (1.2, 3.2), (3.5, 5.0)])                                    # 0.2 s pause: the previous cue's tail
        self.assertEqual(vtt.refine_starts_to_onsets(cues, short_pause, words=words)[0][1]["start"], 3.5)
        tiny = _levels(6.0, [(0.0, 1.0), (2.0, 2.15), (3.5, 5.0)])                                          # 150 ms blip, not a sentence
        self.assertEqual(vtt.refine_starts_to_onsets(cues, tiny, words=words)[0][1]["start"], 3.5)

    def test_claim_never_crosses_the_previous_cue(self):
        levels = _levels(6.0, [(0.0, 1.0), (1.9, 3.2), (3.5, 5.0)])
        cues = [_cue(1, 0.0, 2.2), _cue(2, 3.5, 5.0)]                                                      # previous cue already covers the burst
        words = [{"word": " Hello", "start": 0.1, "end": 0.9}, {"word": " the", "start": 3.5, "end": 3.7}]
        moved, _ = vtt.refine_starts_to_onsets(cues, levels, words=words)
        self.assertGreaterEqual(moved[1]["start"], moved[0]["end"])
        self.assertEqual(moved[1]["start"], 3.5)

    @unittest.skipUnless(__import__("shutil").which("ffmpeg"), "ffmpeg is required")
    def test_audio_levels_decodes_ten_millisecond_frames_from_real_audio(self):
        import math
        import struct
        import wave
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "burst.wav"
            with wave.open(str(path), "wb") as handle:
                handle.setnchannels(1)
                handle.setsampwidth(2)
                handle.setframerate(16000)
                samples = [0] * 16000 + [int(12000 * math.sin(2 * math.pi * 220 * n / 16000)) for n in range(16000)] + [0] * 16000
                handle.writeframes(struct.pack("<%dh" % len(samples), *samples))
            levels = vtt.audio_levels(path)
            self.assertAlmostEqual(len(levels), 300, delta=2)
            self.assertLess(max(levels[:95]), -100)
            self.assertGreater(min(levels[105:195]), -30)
            self.assertLess(max(levels[205:295]), -100)
            moved, _ = vtt.refine_starts_to_onsets([_cue(1, 0.2, 2.0)], levels)
            self.assertAlmostEqual(moved[0]["start"], 0.96, delta=0.03)


def _word(text, start, end):
    return {"word": " " + text, "start": start, "end": end}


class FuzzyEdgeAnchorTests(unittest.TestCase):
    SENTENCES = ["Greek Exegesis: Hagiasthētō", "The word translated hallowed is the Greek root here."]
    WORDS = [_word("Greek", 0.1, 0.4), _word("Exegesis,", 0.4, 1.2), _word("Hagiaesthetou", 1.8, 2.7),
             _word("The", 3.5, 3.6), _word("word", 3.6, 3.9), _word("translated", 3.9, 4.4), _word("hallowed", 4.4, 4.9), _word("is", 4.9, 5.0),
             _word("the", 5.0, 5.1), _word("Greek", 5.1, 5.4), _word("root", 5.4, 5.7), _word("here.", 5.7, 6.0)]

    def test_similarly_spelled_trailing_word_extends_the_cue_end_only_when_opted_in(self):
        plain, rate, fallback = vtt.times_from_alignment(self.SENTENCES, self.WORDS, 0.0, 7.0)
        fuzzy, rate_fuzzy, _ = vtt.times_from_alignment(self.SENTENCES, self.WORDS, 0.0, 7.0, fuzzy_min=0.6)
        self.assertFalse(fallback)
        self.assertAlmostEqual(plain[0][1], 1.2, places=3)
        self.assertAlmostEqual(fuzzy[0][1], 2.7, places=3)
        self.assertEqual(plain[1], fuzzy[1])
        self.assertEqual(rate, rate_fuzzy)                              # acceptance rates still count exact matches alone

    def test_dissimilar_words_are_never_used_as_anchors(self):
        words = [dict(w) for w in self.WORDS]
        words[2] = _word("banana", 1.8, 2.7)
        fuzzy, _, _ = vtt.times_from_alignment(self.SENTENCES, words, 0.0, 7.0, fuzzy_min=0.6)
        self.assertAlmostEqual(fuzzy[0][1], 1.2, places=3)

    def test_similarly_spelled_first_word_never_anchors_a_sentence_start(self):
        sentences = ["Deuteronomy 8:3", "The manna was real food but also a sign pointing forward."]
        words = [_word("Duteronomy", 0.9, 1.4), _word("8", 1.4, 1.7), _word("3", 1.7, 2.0)] + [
            _word(w, 3.0 + 0.3 * i, 3.3 + 0.3 * i) for i, w in enumerate("The manna was real food but also a sign pointing forward.".split())]
        plain, _, _ = vtt.times_from_alignment(sentences, words, 0.0, 7.0)
        fuzzy, _, _ = vtt.times_from_alignment(sentences, words, 0.0, 7.0, fuzzy_min=0.6)
        self.assertEqual(plain, fuzzy)                                   # starts (and here the ends) are exact-match anchored only
        self.assertAlmostEqual(fuzzy[0][0], 1.4, places=3)


class ClipWordsToSpeechTests(unittest.TestCase):
    def test_word_stretched_across_a_pause_is_clipped_to_the_end_of_its_burst(self):
        # "the" starts at 1.0 inside a burst that ends at 2.7; the recognizer ended it at 5.9, past a 0.95 s pause and into the next burst
        levels = _levels(8.0, [(0.5, 2.7), (3.65, 6.0)])
        words = [_word("of", 0.7, 1.0), _word("the", 1.0, 5.9), _word("incorporeal", 5.9, 6.4)]
        settled, changes = vtt.clip_words_to_speech(words, levels)
        self.assertAlmostEqual(settled[1]["end"], 2.74, places=3)
        self.assertEqual(settled[1]["start"], 1.0)
        self.assertEqual([c["edge"] for c in changes], ["end"])
        self.assertEqual(changes[0]["end_before"], 5.9)
        self.assertEqual([w["word"] for w in settled], [w["word"] for w in words])
        self.assertEqual(words[1]["end"], 5.9)                       # input untouched

    def test_short_overhang_into_a_pause_is_left_alone(self):
        levels = _levels(6.0, [(0.5, 2.0), (4.0, 5.0)])
        words = [_word("humanity", 1.4, 2.1)]                         # 0.1 s past the burst end: ordinary recognizer slack
        settled, changes = vtt.clip_words_to_speech(words, levels)
        self.assertEqual(settled[0], words[0])
        self.assertEqual(changes, [])

    def test_word_that_cannot_fit_in_the_last_instants_of_a_burst_is_start_stretched(self):
        # question burst 0.0-1.0; "Yes," was timed 0.87-2.6 but only 0.13 s of the first burst is left, far too little for the word:
        # it is really spoken in the next burst 2.3-2.8, so its START moves there and its end is kept
        levels = _levels(4.0, [(0.0, 1.0), (2.3, 2.8)])
        settled, changes = vtt.clip_words_to_speech([_word("Yes,", 0.87, 2.6)], levels)
        self.assertAlmostEqual(settled[0]["start"], 2.26, places=3)
        self.assertEqual(settled[0]["end"], 2.6)
        self.assertEqual([c["edge"] for c in changes], ["start"])

    def test_word_that_starts_in_silence_and_reaches_the_next_burst_is_start_stretched(self):
        levels = _levels(4.0, [(0.0, 1.0), (2.8, 3.5)])
        settled, changes = vtt.clip_words_to_speech([_word("The", 1.5, 3.0)], levels)
        self.assertAlmostEqual(settled[0]["start"], 2.76, places=3)
        self.assertEqual(settled[0]["end"], 3.0)
        self.assertEqual(changes[0]["edge"], "start")

    def test_word_that_starts_just_before_a_burst_is_left_alone(self):
        levels = _levels(4.0, [(0.0, 1.0), (1.2, 3.0)])
        words = [_word("incarnation", 1.1, 2.0)]                       # 0.1 s of silence before the burst is recognizer slack, not a pause
        settled, changes = vtt.clip_words_to_speech(words, levels)
        self.assertEqual(settled, words)
        self.assertEqual(changes, [])

    def test_word_without_a_pause_inside_it_is_untouched(self):
        levels = _levels(4.0, [(0.0, 3.0)])
        words = [_word("incarnation", 0.5, 1.6), _word("is", 1.6, 2.0)]
        settled, changes = vtt.clip_words_to_speech(words, levels)
        self.assertEqual(settled, words)
        self.assertEqual(changes, [])


if __name__ == "__main__":
    unittest.main()
