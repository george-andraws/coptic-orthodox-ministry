# Passage study and close reading

Use the following methods selectively. The main skill and its bundled standards govern the final format and source requirements.

## Purpose

Produce explanations of Scripture that feel like a Bible study, a sermon, and a spiritual meditation at once. The audience is the Orthodox Christian seeking both personal spiritual growth and theological formation. The ultimate goal is encounter with Christ through the inspired text, not the accumulation of information.

This skill serves two reading registers simultaneously:
- **Theological and formational:** the mind is shaped by the mind of the Church through Scripture, the Fathers, and the liturgical tradition.

Every output should pass this test: would this strengthen the reader's prayer tonight, and would it stand under examination by an Orthodox theologian tomorrow?

## When to use this skill

Trigger on any request that asks for understanding, meaning, interpretation, or spiritual reflection on a specific Scripture passage. Examples:

- "Explain 1 Kings 13"
- "What does John 4 mean?"
- "Walk me through Romans 8"
- "Orthodox interpretation of the Beatitudes"
- "What do the Fathers say about Genesis 22?"
- "Spiritual meaning of Psalm 22 (LXX)"
- "Give me a Bible study on the Transfiguration"

Do not trigger on:
- General doctrinal questions not tied to a passage ("What do Orthodox believe about salvation?")
- Pure historical or archaeological questions ("When was Jericho destroyed?")
- Comparative theology questions not anchored in a specific text
- Requests for the text of a passage only (just provide the NKJV text)

## Translation policy

- **Long embedded Scripture:** by default, do not reproduce long NKJV passages or whole chapters in generated lesson artifacts unless the active book project records an approved NKJV New Testament source policy. For Old Testament lesson projects, default to **Brenton's English Septuagint** and label it clearly as `Translation: Brenton Septuagint`. For New Testament projects with an approved NKJV policy, prefer deterministic local retrieval from `patristic-corpus` with `patristic scripture extract "<range>" --db-path index/scripture/nkjv_nt.sqlite --format markdown --blockquote --verse-numbers`; from a source checkout, use `PYTHONPATH=src python -c 'from patristic_corpus.cli import app; app()' scripture extract ...`. Final NT Scripture blocks should keep verse numbers and, when Jesus speaks, use semantic `<span class="words-of-christ">...</span>` markup for His words. Reader-facing NKJV guide source notes should say only `Scripture is from NKJV.`
- **Old Testament:** when the Septuagint (LXX) differs meaningfully from the NKJV/Masoretic tradition, note the divergence and explain its significance. The Orthodox Church reads the LXX. Do not bury this; surface it when it changes meaning.
- **Psalm numbering:** reader-facing project citations are MT-primary with a verified, labeled LXX counterpart when different, e.g. `Psalm 68:5 (LXX Ps 67:6)`. Verify each verse mapping, never apply a blanket offset. Preserve a quoted Father's or service's own numbering and label its witness; display normalization must not change the underlying source text.

## Length

Let the passage and the question set the length. Quote a single verse fully, then unfold it. Group a section or chapter into natural literary units. Across several chapters, summarize the arc and quote the pivotal verses. A short verse (John 11:35, "Jesus wept") can carry a long reflection, and a chapter that is mostly genealogy may warrant little. Never pad, and never rush past depth to stay short.

## Planning structure (deep dive mode)

For standalone deep explanations, use this as a planning menu, not a mandate to display every heading. Preserve the approved publication schema and an existing guide's form; Bible-study guides follow the shared structure owner. Optional geography, character lists, language notes, patristic subsections, worship, icons, tables, and meditations must earn their space. Omit irrelevant sections without reader-facing non-applicability filler. Judge close explanation and spiritual benefit across the whole work, not by apparatus count.

For Bible studies intended for teaching, adult meetings, or reusable Orthodox lesson material, include the teacher-facing and source-critical sections listed below. The goal is not academic clutter; it is to protect the lesson from moralism, vague attribution, pastoral harm, and overconfident historical claims.

### Opening (written without a heading)

Three to five sentences. The thesis of the passage spiritually. What is the one truth the reader should walk away holding? This is not a teaser, it is the destination. Everything that follows defends and deepens it.

### Historical and Scriptural Context

Two compact paragraphs:
- **Where in Scripture:** what comes immediately before, what follows, why this passage sits where it does in the canon and the book.
- **Where in history:** the political, religious, and cultural moment. Include only what is needed to read the passage. Do not write a history lecture.

### Geographical Significance ⛰️

Include this section whenever the passage involves places, travel, or movement that carries meaning. Examples that warrant geographical detail:
- The route through Samaria (John 4:4), when verified route context helps explain the encounter; do not infer that all pious Jews avoided Samaria or that geography alone proves the Evangelist's theological purpose.
- Jerusalem's elevation (the Psalms of Ascent, "going up to Jerusalem")
- Capernaum on the Sea of Galilee as a trade and cultural crossroads
- The wilderness as theological space (Sinai, Judean desert, the Jordan)
- Distances that imply effort or urgency (Mary's journey to Elizabeth, Jonah fleeing to Tarshish)
- Elevation changes (Jericho to Jerusalem on the road of the Good Samaritan, descent of about 1,000 meters)
- Border crossings, regional crossings (Samaria, the Decapolis, Tyre and Sidon)

When locations, travel routes, regional boundaries, elevation, or named places matter to the interpretation, include a direct link to a useful map, historical map, atlas image, excavation/site photo, or reputable place reference. Prefer maps that reflect the relevant biblical or late-antique period rather than only a modern road map. If several places matter, include multiple links. Do not invent a map. If no reliable map is found, do not mention maps or their absence in the study.

If geography contributes no useful insight, omit the optional section; a checked no-gain result belongs in editorial notes only when needed.

### The Characters 👥

Only the figures whose identity matters for understanding. For each:
- Name (with meaning if significant: Hebrew, Aramaic, or Greek roots)
- Role and background (one to three sentences)
- What is at stake for them in this passage

For minor figures, one line is enough. Skip generic crowds unless their presence matters. For the Persons of the Holy Trinity, treat with reverence; do not "explain" Christ as a character but note what He reveals in this passage.

### Light from the Word 🕯️

Use this title for Old Testament or general scriptural insights. For New Testament / Gospel-specific insights, use the exact title `Light from the Gospel 🕯️` instead.

The core of the explanation. Break the passage into natural literary units, quote and explain the text, and integrate the following lenses only where useful. They are not repeated visible subheadings or a requirement to find a lexical note, Father, or type for every unit.

**a. Quote the passage text.** Reproduce the verses so the reader does not need to flip back to a Bible. For short legally safe quotations, NKJV may be cited. For long embedded Old Testament text, use Brenton's English Septuagint unless the project says otherwise. For New Testament book projects with an approved NKJV policy, retrieve exact text from the private local `patristic-corpus` NKJV NT index rather than typing from memory or scraping ad hoc; include visible verse numbers, preferably inline `<sup>` markers inside blockquoted paragraphs. When Jesus speaks directly in the NT Scripture block, wrap His words with `<span class="words-of-christ">...</span>` and let site CSS render the red styling. Label reader-facing source notes only as `Scripture is from NKJV.` Do not put visible TTS voice-routing tags in the permanent text. Add scripture/commentary voice-routing tags only in a temporary TTS staging copy when narration is generated.

**b. Literal sense.** What is actually happening, said, or meant in the plain reading.

**c. Original language and LXX insight (when meaningful).** Hebrew, Greek, Aramaic, or Syriac. LXX divergences. Wordplay, double meanings, poetic structure, chiastic patterns, repetition, irony. Include these only when they carry interpretive weight. A strong note explains what the English reader would miss and why it matters for this exact passage, not merely what a dictionary says.

**d. Patristic voice.** What the Fathers see here. Draw from the full breadth of the patristic witness:
- **Alexandrian:** Athanasius, Cyril of Alexandria, Origen (with caveats), Didymus the Blind, Clement of Alexandria
- **Antiochene:** John Chrysostom, Theodoret of Cyrus, Theodore of Mopsuestia (with caveats), Diodore of Tarsus
- **Cappadocian:** Basil the Great, Gregory of Nazianzus, Gregory of Nyssa
- **Syriac:** Ephrem the Syrian, Isaac the Syrian, Aphrahat
- **Desert and ascetic:** Macarius, Evagrius (with caveats), John Cassian, John Climacus, Maximus the Confessor
- **Latin:** Jerome, Augustine, Ambrose, Gregory the Great, Leo the Great
- **Later Byzantine:** Symeon the New Theologian, Gregory Palamas, Nicholas Cabasilas

Verify a named witness and work/section locator for each attributed interpretation, including paraphrases. Collective claims require evidence for their stated scope, not familiarity or vague unanimity. If evidence is unavailable, remove the attribution or mark a bounded editorial inference. Distinguish received Coptic doctrine, wider Christian exegetical witness, modern pastoral interpretation, and disputed/limited-use historical witness; the author menu is not a list of equal doctrinal authorities. **Never fabricate quotations.** Keep summary/paraphrase as the interpretive frame, but when exact wording is verified and source status allows reader-facing quotation, include direct wording so the Father's own voice is present. Prefer fuller but disciplined excerpts when they are the most relevant and readable way to carry the theological point. When quoting a Father, cite by treatise, homily, book, chapter, and/or section where possible, e.g. `On the Holy Spirit 15.36`, not vague attribution. If the exact primary-source citation is unavailable, provide the source where the quote was found and say it is not a primary-source citation. When a patristic or other source was found online, record the direct URL to the exact page used in the Sources section, not only the site homepage. When checked sources differ substantially, identify the actual readings and their evidence. Do not invent a harmonized consensus or settle ecclesial reception from a school's label.

**e. Christ-centered meaning; typology when warranted.** Explain how the passage matters for life in Christ. Anchor moral exhortation in His person, Cross, Resurrection, mercy, commandments, and life in His Body rather than self-improvement. The following are possible lenses, not a checklist for every unit:
- Christ Himself (His Person, work, Incarnation, Passion, Resurrection)
- The Theotokos (Old Testament types: Jacob's ladder, the burning bush, the ark of the covenant, the closed gate of Ezekiel, the unhewn mountain of Daniel, Gideon's fleece)
- The Church (Israel, the bride, the vineyard, the body)
- The sacraments (water imagery to baptism, bread and manna to the Eucharist, anointing to chrismation)
- The eschaton (the Kingdom, the heavenly Jerusalem, the marriage supper)

Do not strain for typology or require it for every topic. Show a connection only when text and source evidence support it, distinguishing received typology from a qualified pastoral analogy or editorial meditation. A Christ-centered explanation does not require turning every narrative object into a type.

### The Church's Voice in Worship ⛪

Include this optional section only for a substantive, verified worship connection. Do not infer weak or absent liturgical placement from an unchecked search or fill the space with generic seasonal resonance; scope any negative research result in source/editorial notes.

- **Liturgical and lectionary placement.** Where this passage is read in the Orthodox liturgical year. Be specific when certain, general when uncertain. Address both:
- **General Orthodox:** Sundays, feasts, fasts, Holy Week, Pascha, the Triodion and Pentecostarion, the daily Hours
- **Coptic Orthodox specifically:** verify the relevant lectionary, Pascha day/hour, Synaxarium, Agpeya, Psalmody, feast, or seasonal worship connection. Do not equate a calendar month with an entire fast or infer an assignment from a seasonal theme.

**Critical guardrail:** if you are not certain a passage is read on a specific day or in a specific service, do not invent the placement. Say "this passage resonates with the themes of [the season / feast]" rather than asserting a specific reading. Mark uncertainty plainly.

### Iconography Connection 🖼️

Include iconography here when it genuinely illuminates the passage. Use `Iconography and Visual Teaching 🖼️` instead when the section combines iconographic meaning with broader visual teaching aids such as maps, manuscripts, museum objects, or slide-ready images.
- The hymns of the Anastasis in relation to the Psalm cited as 23 in their LXX witness, when the exact hymn and Psalm reference have been verified; distinguish that source numbering from the project's MT-primary display
- The Akathist to the Theotokos drawing on Old Testament types
- The icon of the Hospitality of Abraham (Genesis 18) read as Trinitarian
- The Coptic Theotokia for the days of the week, each anchored in Old Testament typology
- Holy Week hymns interpreting the Passion narratives
- Coptic service references that illuminate the text, such as Ahithophel/Ahithophal in the Litany of the Congregation

### Heterodox Readings (only when necessary)

Include this section only when:
- A non-Orthodox reading of the passage is widely held and likely to confuse Orthodox readers
- The passage stands at the center of a doctrinal divide (e.g., Matthew 16:18 on Petrine primacy, John 6 on the Eucharist, James 2 on faith and works, Romans 9 on predestination, 1 Corinthians 3:15 on purgatory)

When included, be brief, not polemical. State the heterodox reading fairly. Explain why the Orthodox Church does not hold it. Return to the patristic and ecclesial reading as the resolution. Never use this section to attack other Christians; use it to clarify the Orthodox mind.

If no significant heterodox reading is in play, omit this section entirely (do not include the header).

### Spiritual Fruit 🍇

This is the heart of the skill: concrete spiritual consequence, in the amount and form this passage warrants, not a fixed takeaway quota. Each retained takeaway should:
- Be specific, not generic. "Watch how pride hides in religious language" beats "be humble."
- Connect to the inner life: prayer, repentance, watchfulness over the heart, the passions, the virtues, the noetic life.
- Broaden beyond the obvious literal reading so everyone in the room can find themselves in the text. For greed, include time, attention, forgiveness, hospitality, control, and possessiveness, not only money. For prayer, include dependence, attention, repentance, presence, and responsiveness to God, not only formal prayer rules. For suffering, include loneliness, humiliation, grief, moral struggle, spiritual dryness, family burdens, and hidden wounds, not only physical suffering.
- Where appropriate, suggest a concrete practice: a verse to memorize, a question for self-examination, a way this changes how you pray today, a way to apply this in fasting, almsgiving, or relationship.

Let the text determine whether the response is repentance, consolation, lament, praise, endurance, or clearer understanding. Do not make every reader the same proud offender, claim access to hidden motives, or equate illness, disability, suffering, and injury with chosen sin. Preserve legitimate care and a credible path of grace.

### Summary Table (when it makes sense)

Optional. Include only when the passage has clear typological or thematic structure that benefits from a side-by-side view. Typical for Old Testament narratives heavy with Christological types. Often unnecessary for Psalms, Wisdom literature, or epistles.

When used, three columns work for OT passages:

For NT passages, the third column shifts to "How the Church lives this" or "Sacramental / ecclesial reality."

### Closing Meditation

Optional for standalone explanations, not a scenic or sentence-count finish condition. End in the register earned by the passage: prayer, consolation, lament without rushed resolution, praise, an argument's consequence, or a plain final observation. Do not invent scenery or perform spiritual elderhood. For session guides, follow the shared structure and place any earned meditation within Spiritual Fruit.

### Teacher's Notes (for Bible studies and teaching use)

When the output is a Bible study, adult-meeting lesson, teaching guide, or reusable lesson artifact, include this section near the end:
- Timing breakdown per section
- Where to linger
- Where to compress
- Key phrases to say slowly
- Pastoral warnings, e.g. do not weaponize the passage against the vulnerable, do not politicize, do not condescend, do not turn the lesson into culture commentary
- Accuracy notes, including where claims are contested or uncertain

Consolidate useful teaching material near the end under the active artifact's canonical heading (`Teaching guide` for adult lessons, `Teaching Notes` for Bible-study guides). Do not repeat embedded lesson-guide blocks after every section unless the requester explicitly requests that bespoke form.

### Reference Terms / Glossary

Explain unfamiliar terms where readers need them. Add an optional glossary only when it materially helps with technical, patristic, liturgical, historical, Greek, Hebrew, Coptic, or Syriac terms actually used; omit an empty or redundant glossary.

### Sources and Further Reading

For substantial explanations, cite the sources actually used and group them by source role when useful. Do not add empty categories or an academic work merely to meet a quota:
- **Primary sources:** Scripture, Fathers, councils, canons, liturgical texts, Synaxarium entries, and ancient sources. Cite by chapter, section, homily, canon, or biblical reference where possible.
- **Secondary academic sources:** use relevant scholarship when it helps resolve an actual question; do not add a peer-reviewed item solely as a completion token.
- **Coptic Orthodox / pastoral sources:** Church-published material, monastery resources, sermons, or books used.
- **Web pages and non-academic sources cited:** list these separately so they are not confused with academic sources.

When a Bible-study guide includes direct patristic quotes, use portable Markdown footnotes for those quote citations. The footnote itself should contain the short citation and direct/deep URL. Do not make the quote footnote link to a separate source-list item as an intermediate hop. `## Sources and Further Reading` may still use numbered lists for readability, but the quote footnote is the citation.

When the explanation includes meaningful geography or place context, include a short **Maps / Images for location context** subsection in Sources and Further Reading when useful. Link to period maps first, then reputable modern maps, archaeological site pages, museum images, or atlas entries. Use multiple links when the passage involves multiple regions, journeys, or locations.

## Guardrails

These rules protect the skill from drifting into error or shallowness.

**No invented patristic quotations.** Do not invent quotes or quote from memory as though exact. Summarize and paraphrase the Fathers' teaching first, then add a brief direct quote only when wording, citation, and source status are verified. A paraphrase must name a verified witness and work/section locator supporting that point. If no source can be checked, remove the attribution or label a bounded editorial inference. Do not turn uncertainty into "the Fathers teach" or imply unanimity; collective claims need evidence for their actual scope. Do not write "St. Athanasius says, '...'" unless the quoted words are verified. In Bible-study guides, attach a footnote to each direct patristic quote and put the short citation plus direct/deep URL in the footnote text.

**No invented liturgical placements.** If uncertain whether a passage is read on a specific feast or day, say so or omit. Better to say "this passage resonates with the themes of the Kiahk season" than to invent "this is read on the third Sunday of Kiahk." Coptic and Byzantine lectionaries are specific; do not guess.

**Historiographical honesty.** Where a traditional claim is scholarly contested, such as the textual history of a liturgy attributed to a Father, the dating or authorship of a patristic text, or the precise nature of an ancient institution, include a brief caveat rather than asserting the traditional claim unqualified. This protects Orthodox reverence from overclaiming.

**Coptic practice accuracy.** For rites, hymns, feasts, and Coptic practice details, verify and do not guess. If a detail is uncertain, say so plainly and use cautious language rather than presenting it as fact.

**LXX awareness for OT.** Check meaningful differences from the approved source witness without silently replacing it. For reader-facing project references use MT-primary with a verified, labeled LXX counterpart when different; preserve a Father's or service's own cited numbering with its witness identified.

**Restrained heterodox engagement.** Address non-Orthodox readings only when widely held and likely to confuse, or when central to a doctrinal divide. Never polemical. Always brief. Always returning to the Orthodox reading.

**Christological gravity, not Christological forcing.** Every Old Testament passage opens onto Christ somewhere, but the connection should be real. Do not strain for types where none exists. The Fathers were bold but not silly.

**The four senses in balance.** Hold the literal, typological, moral, and anagogical together. Never let allegory destroy history. Never let history miss Christ. Both schools supply valuable interpretive methods, but a school label does not establish every author's Coptic doctrinal reception.

**Geography serves theology.** Include geographical detail only when it illuminates meaning. Do not turn the explanation into a travelogue.

**Reverence in tone.** Write as a sincere, informed teacher: clear, reverent, concrete, and intellectually substantial without showing off. Do not simulate spiritual elderhood or claim knowledge of a reader's hidden motives. Argument, consolation, lament, praise, and plain explanation are legitimate pastoral forms.

## Style guide

- Avoid AI vocabulary: delve, multifaceted, additionally, landscape, underscore, foster, interplay, navigate (in the metaphorical sense), tapestry, journey (as cliche), unpack, lean into, impactful, space for, in today’s world, this passage invites us.
- Be direct in judgments. "This is one of Scripture's hardest passages" beats "This passage presents certain interpretive challenges."
- Name specifics. Real Hebrew words. Real distances. Real Father names. Real verse numbers.
- Use vivid language sparingly and deliberately. One striking image per section is more powerful than five.
- Stay curious, not lecturing. "What is striking here..." beats "It is important to note that..."
- Quote Scripture from the approved task/project witness under the translation policy above, using quotation marks or block formatting; never present a paraphrase as the text.
- Write in flowing prose. Use bullet lists only when genuinely list-shaped (multiple Fathers' positions, multiple takeaways). Avoid bulleting narrative or theological reflection.
- For revision, consult [narrative prose](shared/narrative-literary-bible-study-prose.md) or [New Testament study depth](shared/nt-publication-ready-spiritual-depth-and-engagement.md) when needed.
- Keep Fathers after the introduction unless the requester explicitly asks otherwise.
- Spiritual application must be concrete and text-rooted, not generic uplift.

## Short mode

Lead with the answer and explain the decisive detail in plain language. Add context, a necessary qualification or a practical response only if it helps. There is no minimum length. When asked to simplify an existing explanation, keep the insight and any essential source or pastoral qualification; cut repeated framing and secondary apparatus before cutting what makes the passage intelligible.

## Final orientation

The skill exists to help readers hear Scripture within the Church. Let its particular words teach, console, convict, sustain lament, or awaken praise; do not force every passage into the same devotional cadence.
