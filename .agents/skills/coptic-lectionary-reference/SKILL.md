---
name: coptic-lectionary-reference
description: Verify Coptic Orthodox readings, feast days, and commemorations.
version: 1.0.0
license: CC-BY-4.0
---

# Coptic Lectionary Reference

Use for dates, feasts, services, Pascha hours, reverse Scripture lookups, or Synaxarium commemorations in the Coptic Orthodox Church. Answer a direct lookup plainly; use the findings to support a lesson or study rather than turning it into a calendar report.

## Verify the appointment

1. Start with [`@andraws/lectionary-data`](https://www.npmjs.com/package/@andraws/lectionary-data). For a current lookup, resolve the registry's `latest` once, use that exact published version throughout, and note its provenance. Use a named older version only for an explicitly historical comparison. Read the published data without upgrading an existing project; if you download the data archive, validate it against the registry's `dist.integrity` before reading it. Inability to access the package is a verification limitation, not proof that a reading is missing.
2. **Date to readings:** check `data/daily/` for the civil date, then identify the Coptic occasion and precise service. For Pascha, check the day or Eve and hour; for Bright Saturday and other special rites, check the named service or subservice. Check the specific date for Sunday, feast, or seasonal substitutions before claiming the same readings recur every year.
3. **Passage to services:** use `data/reverse_lectionary_index.jsonl`. Check book aliases, overlapping ranges, and the relevant service families before reporting no match. Use the package's `isCurrentReading` predicate for current appointments; neither an identical verse label nor the absence of a removal marker makes a historical witness current. Preserve source-specific variants and the printed reference. For Psalms, label MT/NKJV and LXX numbers separately, compare the actual words before mapping between editions, and leave unresolved coordinates unresolved. Never apply a flat numerical offset.
4. **Commemoration:** look up `data/synaxarium/synaxarium.json` separately. A title tells you what the catalog names. It does not supply the saint's life, say whether the entry is read aloud, or explain why Scripture was chosen. Confirm the entry's account before identifying a namesake with a biblical person.

For a specific omission or a reproducible discrepancy, consult the relevant primary service book, Synaxarium entry, or documented church source. Keep the source's edition, service, and limits explicit. Do not use routine browsing to reconfirm usable package data; do not mistake daily and reverse views of the same source for independent witnesses. When quoting Scripture, use the requested Bible edition and distinguish its wording from the service text.

## Write for the person at church

- **Lead with the occasion, service, and reading.** Say “the Eleventh Hour of Good Friday,” not an internal service code. Use plain wording for uncertainty, and put provenance, edition qualifications, and the package version in a brief note or footnote.
- **Explain what the faithful can hear.** Start from a word, action, or image actually present in the appointed excerpt. If a wider chapter helps, name it as background. Distinguish direct proclamation, a shorter selection or overlap, a passage heard within a whole-book reading, an adapted prayer, and a ritual echo. Verify companion readings in the same service before drawing a connection. Offer a pastoral reading of the juxtaposition without claiming an undocumented reason why the Church chose it.
- **Offer one fitting response when useful.** Invite the reader to listen for a particular prayer, reread a few verses before the service, or carry one petition into prayer. A simple lookup needs no application. In lessons and studies, omit an empty worship section; mention a gap only when silence would mislead. Say “I found no direct appointment in the sources checked,” not “the Church never reads it.”

Example: “At the Eleventh Hour of Good Friday, Exodus 12:1–14 recounts the first Passover. Listen for what the households do with the lamb and its blood. Then hear that story as you stand with the Church at the Cross.” The appointment in this example is documented in `@andraws/lectionary-data` 1.3.13 from a retained Coptic Reader witness; the last sentence is an invitation, not a claim about the history of the appointment.

When reusing the dataset, follow its attribution: “Coptic lectionary data from Light and Logos (andraws.net), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).”

## Detailed guidance

For a fuller treatment, consult [Reading assignments and liturgical context](references/field-guide.md). Choose the relevant examples for the requested subject.

- [Obadiah: Synaxarium commemoration vs lectionary reading](references/obadiah-synaxarium-not-lectionary-reading.md)
- [Wisdom of Solomon Pascha-reading lookup precedent](references/wisdom-of-solomon-pascha-readings.md)
- [Lamentations in Holy Pascha Lookup Note](references/lamentations-holy-pascha-placements.md)
- [Source-clock and archived Sunday qualification](references/source-clock-and-archived-sunday-qualification.md)
