# Reading assignments and liturgical context

Use the following methods selectively. The main skill and its bundled standards govern the final format and source requirements.

## Checking a disputed reading

Start with the published lectionary package. For a discrepancy, compare the entire dated service against the primary source, including the selected day, hour, service, reading order and actual words. Count appointments once even if they span several rows. A repeated verse at different hours can represent separate appointments.

Establish four things independently. What did the source say? Which clauses correspond in the chosen edition? Does the occurrence recur or apply only on that date? What does the installed reader actually display? Document any unresolved question at the appropriate step. A missing search result alone cannot establish that a service has no readings.

For Holy Week, consult [the Pascha source guide](shared/pascha-readings-rites-fathers-source-map.md).

## What the skill is for

The lectionary package is built for two-way lookup:

1. **Day -> readings**
2. **Passage -> days / occurrences**

It also includes a special Pascha/Holy Week structure organized by **day and hour**, not just by date.

## Psalm numbering rule

Coptic liturgical Psalm usage is LXX/Septuagint in principle, but lectionary datasets and external comparators may store **English/NKJV/Masoretic-looking Psalm references**. Do not assume every stored Pascha or Katameros row is already LXX.

Rule:
- keep every source citation as written and label its convention when known (`lxx_liturgical`, `mt_nkjv`, or `mixed_bilingual`)
- follow the published package convention: MT/NKJV primary numbering with explicit LXX annotation. Preserve literal liturgical source numbering separately in `source_ref` and `source_convention`, with qualified `canonical_mt_ref`, `canonical_lxx_ref`, `canonicalization_confidence`, and `canonicalization_note`; never convert an unresolved source selection merely to fill the primary frame
- if helpful, show MT/NKJV equivalence in parentheses, e.g. `Psalm 50 (MT Psalm 51)`
- do not silently renumber Psalms to Protestant/NKJV style, and do not silently force NKJV-looking stored refs into LXX without reporting the conversion
- verify the actual quoted clause and its verse label in each consulted edition; superscriptions/titles can shift verses as well as chapters. Keep the service's printed selection label separate from an explanatory NKJV/LXX Bible cross-reference, because copying a chapter-shifted package label can still point to the wrong verse
- inspect edition footnotes and complete selected bodies at split seams before calling a label universally wrong: a digital Brenton continuation may restart its displayed verses while documenting original continuation numbers, and a title can share verse 1. Distinguish a full MT-unit covering locus from the service's actual selected clauses; redistributed sun-tabernacle or Judah clauses may require only part of an additional Brenton verse. Preserve omitted clauses, source-only holds and inactive witnesses rather than expanding appointments to fill a numeric counterpart.
- for exact Psalm work, prefer the verified Psalm text and LXX-based text over a simple chapter-shifted NKJV lookup
- inspect normalization/disposition exclusions before interpreting a missing Psalm row as missing worship evidence; a passage with no MT counterpart can be excluded by consumer coordinates while remaining explicit in the service text
- for Psalms Bible-study work that titles notes by NKJV number with LXX in parentheses, query both the expected LXX/Coptic number and the printed/English number preserved in the edition crosswalk before assigning lectionary usage; Psalm 19 and Psalms 20-22 are known examples where crosswalk rows preserve printed/English citations while the Brenton chapter is shifted
- when searching Psalms in lectionary CSVs, avoid broad raw-text matching because `19.` can be the Psalms book code; prefer structured `passage`, `source_ref`, `normalized_ref`, and `normalized_segment` fields, and confirm Agpeya combined-list matches before claiming an hour placement
- when Bible explanation work depends on a Psalm, load `orthodox-biblical-explanation` with the verified Psalm text in mind

## Day-type significance rule

Do not treat lectionary readings as just calendar assignments. The Church uses them to interpret the day.

- feast of the Lord
- paramoun / preparation day
- Holy Week / Pascha hour
- Great Lent
- Holy Fifty Days / Pentecost season
- memorial / saint-linked / martyr-linked / hierarchical commemoration

If the lectionary title and the Synaxarium context matter, do not guess the commemorative type from the passage alone.

## Holy Week / Pascha rule

Treat Holy Week/Pascha as a separate structure.

Use day/hour granularity when needed:
- Hosanna Sunday
- Monday through Wednesday of Holy Week
- Great Thursday
- Good Friday
- Bright Saturday

Do not flatten Pascha into ordinary annual readings.

For Holy Week / Pascha reverse lookup, source text and direct day/hour rows control over generated chapter indexes. The chapter index is downstream of the Pascha CSV and can inherit CSV mistakes, so use it as verification output, not as the first or final authority when the question is specifically about Pascha. Resolve disagreements against the qualified source document after the package-first exception gate. If dataset repair is authorized, correct the upstream data and regenerate the affected projections. If only manuscript revision is authorized, correct the study from the verified source, disclose a relevant index gap, and report the dataset repair separately; do not make a package rebuild a prerequisite for correcting known false prose.

### Edition-aware appointment gate

Before applying an appointment to a guide in another edition, preserve the service’s printed reference and compare the actual opening, closing, and interior text with the guide’s Scripture. Identical chapter/verse labels, or a populated `canonical_lxx_ref`, do not certify Brenton correspondence. Record a verified content counterpart separately and distinguish a complete reading from an overlap or a partial endpoint verse. Before explaining the placement, identify the clauses actually present in the selected excerpt and distinguish them from themes supplied by the wider chapter; agreement on Psalm identity or companion Gospel does not establish that every theme in the lesson is proclaimed in that selection. Retain an omitted wider-Psalm theme as biblical context, not as words read in that service excerpt.

Recheck companion readings used to support a study's worship connection, not only the study book's own appointments. An edition may agree on Exodus while differing on an accompanying prophecy; authenticate the complete day/hour list before writing an unqualified current-practice claim. For disputed placement or retained-book recovery, establish the actual source heading and bounded subservice before attaching companions: a date or familiar Gospel does not identify Matins versus Liturgy, and a rite-wide main-readings group does not make its Gospel accompany Psalms at an earlier offering of incense. Inspect heading transitions and the table of contents where needed. Distinguish a complete indexed group from the whole rite; retain a genuinely attested full Psalm in its named printed subservice even when the package indexes only a later excerpt, while preserving the witness's edition and current/historical confidence limits. Verify apparently duplicated page locators against each separate PDF's actual page object and printed service heading before changing them, since different week books can legitimately start their Exodus readings on the same page.

Do not transfer an appointment merely because a reordered chapter contains the same broad subject. A consecration reading that starts with inspection and blessing does not appoint an earlier garment-making passage. Likewise, distinguish a reading ending with completed construction from another continuing into cloud and glory; their liturgical interpretation depends on that boundary.

When reusing frozen primary-source captures, verify their hashes against the source manifest and corroborate the current dataset’s occurrence identities. Describe them as preserved source evidence, not a fresh inspection of a historical worktree. Keep absence claims scoped to the sources and service families actually consulted. A newly found adapted prayer is optional enrichment, not a refutation of an absence statement restricted to direct verse-addressed appointments. Evaluate composite worship summaries appointment by appointment; retain an unresolved or qualified constituent explicitly rather than marking the whole summary verified.

- Render Bible-study appointments in reader-facing Church language, including human-readable `lectionary` metadata. Keep numeric weekday fields, service-family identifiers, raw reading-slot codes and database filenames in internal datasets or provenance audits. Expand ordinal Old Testament slots into ordinary words; preserve source identity and local-only verification limits rather than implying a printed service-book authority.
- Decode weekday numbers from the source implementation and corroborate dated readings; do not assume an ISO or zero-based convention. A combined Great Lent/Nineveh storage family is not evidence that a passage is read in both fasts. Retain the broader family only where the underlying reference really spans both.
- Treat bulk wording cleanup as contextual editing, not unrestricted noun substitution. One database record may contain several companion readings, not one Scripture reference. Check complete changed paragraphs for duplicated determiners, plural-subject agreement, altered confidence qualifiers, calendar replacement collisions and folded YAML labels; a zero raw-code scan alone does not prove clean prose. Bind independent approval to corrected final bytes and rescan the live corpus to account for concurrent changes.

- Do not guess lectionary placement from memory.
- When maintaining Coptic Orthodox Lessons notes, preserve sound `lectionary` frontmatter and do not fabricate a placement to fill metadata. Before treating an empty index result as uncertainty, distinguish absent source evidence from an indexing or coordinate-conversion omission. When qualified source text establishes the appointment and manuscript correction is authorized, reconcile frontmatter and worship prose to that evidence; an index gap must not preserve a known false absence claim.
- If deriving `passages` for Psalm study-guide frontmatter, use the note's `psalm_nkjv` value as the NKJV/Masoretic source and preserve `psalm_lxx` for crosswalks. If split/merged numbering looks irregular, flag it rather than guessing.
- Do not mix MT and LXX Psalm numbering in the same line without labeling both.
- Do not assume a passage has only one liturgical use.
- Do not assume every memorial day is labeled cleanly in the scraped data.
- Do not assume the ordinary annual Katameros contains all readings for Bright Saturday, baptisms, weddings, ordinations, or unction of the sick.
- Do not conflate the crowning Gospel with the Wedding at Cana miracle; crowning commonly uses Matthew 19:1-6 unless a source explicitly says otherwise.
- Expand saint-name and family-name aliases before claiming catalog absence. Treat a titles-only Synaxarium entry as evidence of a named commemoration, not of its narrative or identity with a biblical person. Verify the entry's account and distinguishing details before linking a namesake to an apostolic coworker or biblical family; name agreement alone supports neither identification nor exclusion. Preserve unresolved matches as candidates and qualify the claim rather than inventing an identity.
- If a special-service source is only partially recovered, mark it as partial instead of filling gaps from inference.

## When to apply this skill during Bible explanation work

If a Bible-study or passage explanation asks where the passage is read, why it is read, or what liturgical day it belongs to, this skill should be consulted before writing the answer.

It should also be loaded alongside `orthodox-biblical-explanation` when a passage explanation needs liturgical placement accuracy.

## Practical output standard

When answering a lectionary question, give:
- the day or passage lookup result
- the liturgical context
- any Psalm numbering clarification if relevant
- any caution if the day type is only partially supported by available metadata
- for special services, the exact rite variant, subservice and reading table, or an explicit gap note if only part is sourced. Preserve a specified memorial interval, pre-sanctified variant, and first/second Liturgy sequence rather than broadening them into an entire funeral or consecration family; a correct passage does not establish a wider service scope.

Be direct. Prefer exact references over broad summaries.
