# Gospel CopticIconography.com Sourcing Pattern

## When this applies

- The task is an audit/source-planning pass, not guide editing.

## Source hierarchy learned from the Gospel audit

Prefer, in order:

1. Genuine Coptic source pages with the image and explanatory context:
   - CopticIconography.com posts by Dr. Stéphane René
   - Coptic church icon-gallery pages
   - Coptic monastery/church pages
   - Named Coptic iconographer portfolio pages
2. File-level Wikimedia Commons pages when the image is clearly Coptic/Orthodox and rights are explicit.
3. Broader Orthodox/Byzantine sources when no Coptic source is available.
4. Western art or generic Bible illustration only as fallback.
5. St-Takla can be useful for source discovery and citation leads, but do not treat it as automatically preferred or rights-cleared. Use it when the page clearly identifies a Coptic icon or monastery/iconographer source and no stronger source is verified.

## CopticIconography.com extraction pattern

- Check the main page and sitemap for related posts.
- Useful recurring Gospel images found there included:
  - Good Shepherd: `https://copticiconography.com/2020/02/15/icon-of-the-good-shepherd/`
- Extract image context from nearby text, not only filenames. The surrounding prose often identifies the scene, artist, church, and date.
- Verify direct image URLs with HTTP HEAD or GET before writing them into artifacts.

## Cross-gospel replacement rule

If a source is a strong Gospel-event source that appears in multiple Gospels, consider all parallel rows, not just the Gospel named in the immediate task. Apply only when:

- The row already has a placement slot, so source replacement does not increase chapter density.
- The new source is materially stronger than the current row.
- The event is the same Gospel parallel, not merely thematically related.
- The chapter PLACE count remains at or below five.

Good cross-gospel candidates:

- Feeding the five thousand across Matthew, Mark, Luke, and John.
- Transfiguration across Matthew, Mark, and Luke.
- Crucifixion across all four Gospels.
- Resurrection / Anastasis across all four Gospels when the row represents the Resurrection witness.

### Attribution example

For the Feeding of the Five Thousand, verify the attribution and reuse rights before using this example.

- Direct image URL: `https://copticiconography.com/wp-content/uploads/2020/02/feedingthemultitude.jpg`
- Attribution: `The Feeding of the Multitude, Isaac Fanous, Holy Virgin Los Angeles`

Consider that source for each true Feeding 5000 Gospel parallel where it appears: Matthew 14, Mark 6, Luke 9, and John 6. Do not apply it to Feeding 4000 rows.

## Artifact update boundaries

For audit/planning passes:

- Do not edit Gospel guide files.
- Do not download images unless the requester explicitly asks for asset execution.
- Keep source/citation and reuse rights separate. `Online source, rights unclear unless separately confirmed` is acceptable for non-open source pages.

## Verification pitfalls

- Verify:
  - source table row shape,
  - gaps table row shape separately,
  - every placement block has a source row,
  - max PLACE count per chapter is <= 5,
  - no local image files were downloaded under audit artifacts,
  - generated JSON parses,
  - source page and direct image URLs return HTTP 200,
  - no Gospel guide files changed.

## Reporting

Final report should include:

- Changed audit artifacts.
- New review/report files.
- Number of source replacements applied.
- Scenes upgraded.
- Verification counts and any caveats.
- Explicit statement that no guide files and no image downloads were changed, when verified.
