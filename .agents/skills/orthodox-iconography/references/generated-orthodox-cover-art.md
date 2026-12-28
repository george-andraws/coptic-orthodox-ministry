# Generated Orthodox-Style Cover Art

Use this reference when generating AI cover art for Orthodox Bible-study projects, especially icon-style biblical covers.

## Workflow

1. Treat generated icon-style art as a **candidate cover**, not as a final icon, until a human or vision-capable review confirms visual suitability.
2. Prompt with explicit Orthodox/Coptic/Byzantine constraints:
   - reverent, liturgical, prayerful tone
   - flat sacred space, egg-tempera texture, gold-leaf background, inverse perspective
   - humble holy figure, not fantasy heroism or political triumph
   - no photorealism, no Renaissance drama, no modern objects, no weapons as focus
   - no text unless absolutely necessary; prefer blank scrolls to avoid garbled lettering
3. Generate at least two variants when the first may be used publicly. Tighten the second prompt around failure modes observed or likely: no text, no fantasy armor, no distorted hands, no clutter, no modern tools.
4. Save outputs under the book-local `assets/` folder with clear candidate names such as `cover-01.png`.
5. Verify the files mechanically before reporting them:
   - file exists
   - non-zero size
   - expected dimensions/aspect ratio
   - image library can open it
   - duplicate temporary/unsuffixed files are removed or clearly named
6. Record them in the project resource note as AI-generated candidate covers pending visual review. Do not silently insert them as official series art unless the requester explicitly approves.
7. If automated vision review is unavailable, say that directly and mark the files as candidates pending visual review. Do not encode the tool failure as a durable limitation; only preserve the candidate-review workflow.

## Suggested prompt skeleton

```text
Orthodox icon-style Bible study cover for the Book of <BOOK>, 16:9 landscape.

Scene: <biblical figure/scene>, haloed and prayerful, humble and solemn, with holy grief and hope where appropriate. Include <key biblical setting>. Leave a clean open area for title overlay.

Theology and tone: <restored worship / repentance / mercy / covenant faithfulness / etc.>. The image should support Orthodox teaching, not fantasy, nationalism, spectacle, or sentimental decoration.

Style: traditional Coptic Orthodox / Byzantine iconography, egg tempera texture, gold-leaf background, flat sacred space, inverse perspective, frontal sacred composition, elongated face, contemplative eyes, restrained expression, rich but reverent colors, ornamental icon border.

Strict negatives: no words, no inscriptions, no illegible text, no modern tools, no photorealism, no Renaissance realism, no fantasy armor, no weapons as focus, no dramatic action pose, no cartoon style, no extra limbs, no distorted hands, no excessive clutter.
```
