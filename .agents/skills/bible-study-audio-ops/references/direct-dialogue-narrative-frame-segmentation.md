# Direct-dialogue segmentation with narrative frames

Use this reference when one Scripture sentence or verse combines a narrator or messenger frame with direct speech from another role.

## Problem

A single Scripture paragraph can contain all of these at once:

- an HTML verse marker such as `<sup>9</sup>`;
- an Evangelist frame such as `Then the woman said to Him,`;
- the character's quoted speech.

Routing the whole paragraph to the character makes the character narrate the frame. Matching the frame before removing the verse marker misses the split entirely. Broad label matching can also steal another character's line, such as a paragraph containing `Rabbi` being assigned to the wrong speaker.

## First-person prophetic narration

Do not automatically classify every reporting clause as neutral narration. In a first-person prophetic vision or memoir, clauses such as `I saw`, `I heard`, `I looked`, `the word came to me`, and `he said to me` are the prophet's literary voice and must use the approved prophet voice. Split the clause from the Lord's or another character's following utterance, but keep the carrier clause with the prophet. Reserve the neutral Scripture narrator for truly editorial or third-person framing that is not attributable to the prophet. Test this explicitly against representative opening, middle, and closing vision transitions before production.

## Reliable staging order

1. Keep semantic words-of-Christ spans intact long enough to route Jesus exactly.
2. Parse and remove a leading verse-number element from the spoken text. Keep the verse number visible in source Markdown, but do not speak it.
3. Match only an anchored, explicit narrative-frame pattern at the beginning of the remaining text, for example `Then the woman said to Him,` or `The disciples said to one another,`.
4. Emit the frame as Evangelist/Scripture narration.
5. Emit only the quoted reply as the named character.
6. Route genuinely collective speech to the group voice approved for this passage. Do not split a crowd into invented individuals or transfer another book's communal casting without approval. If the user approves the Scripture narrator for anonymous dialogue, retain separate individual/group role keys with the same provider-qualified voice; semantic ownership and voice identity are different fields. For impersonal formulas such as `therefore they say`, distinguish a reported proverb from an actual dialogue turn, and never assign the proverb to the person it describes.
7. Use exact source-derived role rules, not loose keyword precedence. A title such as `Rabbi` identifies the addressee, not necessarily the speaker.

Representative implementation shape:

```python
stripped = re.sub(r"^<sup>\d+</sup>\s*", "", text.strip())
match = FRAME_RE.match(stripped)  # FRAME_RE must be anchored with ^
if match:
    frame = match.group(0)
    dialogue = stripped[match.end():].lstrip(" \u201c\u201d\"")
```

## Malformed and nested quotation layouts

Do not send every multi-turn verse through a helper that requires balanced opening and closing quotation marks. Canonical source transcriptions can contain a final unclosed quotation or irregular semantic HTML even when every spoken word is present.

For each exceptional verse:

1. Preserve the raw source text unchanged.
2. Count the opening marks, closing marks, and semantic-span boundaries that actually exist.
3. Map the physical speaker sequence from the verse, including narrative carrier text between utterances.
4. Slice only at those reviewed ordered boundaries. Assign an unclosed final slice through end-of-verse rather than inventing punctuation or dropping it.
5. Keep a quotation nested inside one speaker's continuing speech with that physical speaker unless the source establishes a separately performed voice.
6. Assert the expected boundary counts and exact ordered concatenation of every slice back to the raw verse. Fail closed if a later source edit changes the shape.
7. Add the complete raw verse as a regression fixture before running the broader corpus.
8. Clean each emitted slice and the complete verse independently, then assert that whitespace-normalized ordered concatenation of the cleaned slices equals the cleaned complete verse. Include a narrator → character → narrator → character fixture whose interior reporting frame begins `and he said,`; generic label cleaners can strip a meaningful leading conjunction from a short slice even when the complete verse stays correct. Fix the cleaner's structural classification, not the canonical wording or equality gate.

Use character positions only as runtime-discovered boundaries, never as permanently hard-coded offsets. HTML cleanup happens after role ownership is established.

When a reporting formula such as `And he said, ` occurs more than once in one verse, enumerate all exact matches and select the reviewed occurrence explicitly rather than using the first substring match. Assert the expected total occurrence count and freeze the source hash so source edits cannot silently shift the selected turn. At an interior transition, switch to the Scripture carrier at the formula's start and to the replying character after the formula; splitting only after the formula leaves the previous character narrating it. Include a complete repeated-formula verse as a regression fixture and verify both raw reconstruction and cleaned spoken reconstruction before synthesis.

## Pre-generation routing audit

Print or serialize every staged direct-dialogue segment with role and text. Review at least:

- every named character;
- crowd/group lines;
- lines containing titles such as `Rabbi`, `Sir`, `Lord`, or `Master`;
- paragraphs with reporting clauses before or after the quotation;
- the first and last line assigned to each role.

Compare semantic Christ-span count with staged Jesus-segment count. Also compare expected speaking-role inventory with staged role counts. Counts alone are insufficient: inspect the actual text because a wrong line can replace a missing one while totals still match.

## Nested reporting formulas

A single line can contain several carrier layers before the utterance, such as a narrator introducing a prophet, the prophet instructing messengers, and the prophet reciting an attribution. Parse from the outside inward and keep all carrier clauses with the active human speaker through the final attribution punctuation. Assign the target voice only to the actual message that follows. Add an anchored fixture containing the complete source line, because a test using only the final `Thus saith` substring will miss the real boundary.

Handle closing attribution formulas explicitly: in `[divine utterance], saith the Lord`, route the utterance to the Lord and the terminal attribution to the prophet. For named-human speech, route the narrative frame to the Scripture carrier and the utterance to the named speaker, including prayers addressed to God. Apply these exact source patterns before generic `Thus saith` or first-person rules.

After staging, verify artifact triples, frontmatter cardinality, no HTML or role-tag leakage, no spoken verse labels, exact role counts, duration, and local STT samples around every newly split boundary.
