# Splitting a book into decks

## What `ingest_book.py` gives you

- Units come from the PDF/EPUB table of contents at `--level` (1 = chapters). Without a TOC the book is cut into `--chunk` pages.
- Front matter, index and bibliography units are dropped unless `--keep-front`.
- Estimated slides per unit: `6 + 1.3 × sections + 0.5 × figures + words / 650`. It is a rough guide calibrated to
  lecture decks of 35 to 55 slides; trust your reading of the chapter over the number.
- Proposed decks: chapters are packed greedily toward `--target` slides inside `--min`..`--max`;
  a chapter above `--max` is split into parts by its sections.

## Rules for the final split

1. **One deck = one lecture = one coherent topic.** A student should be able to name the deck in three words.
2. **Size:** full lectures 35 to 55 slides, short topics 12 to 20. A chapter that would need more than about 60 slides becomes two decks split at a section boundary (name them like "Async Processing" and "Async-2").
3. **Merge** short neighbouring chapters only when they share a theme (for example "Supervised learning" with "Shallow networks"). Never merge unrelated chapters just to hit a size; a short deck is fine.
4. **Drop or demote** notation, appendices, exercises and history chapters unless the user wants them; their useful parts become slides inside other decks.
5. **Follow the course order** if the user has a syllabus; otherwise follow the book order. Number decks consecutively.
6. **Book parts become dividers.** If the book groups chapters into parts or layers, reflect that in section dividers ("Layer 1: ...") inside the deck that covers it.

Present the split as a table and wait for approval:

| Deck | Title | Book chapters | Pages | Est. slides | Running example |
|---|---|---|---|---|---|

## Planning one deck

1. **Read** the chapter file in chunks of about 15 pages. For each section note: the one claim it makes, definitions, the mechanism, numbers and worked examples, pitfalls, and figures that carry information.
2. **Outcomes:** 3 to 7 "After this session you can ..." statements. Every outcome must be taught by at least one slide and checked by the exit ticket or a think slide.
3. **Parts:** usually the book's sections, merged to 3 to 7 parts of 4 to 9 slides each. Name each part with a divider title and a one-line subtitle that says why it matters.
4. **Running example:** pick one scenario and reuse it in every part (the book's own example first).
5. **Slide budget per part:** divider, a motivating slide (problem or question), definition or model, mechanism (flow, steps or figure), example with real numbers or code, trade-offs or pitfalls (compare, mapping or table), and one think slide in roughly every second part.
6. **Figures:** pick at most one book figure per two or three slides. Redraw simple box-and-arrow figures with `flow`; crop plots, dense diagrams and annotated screenshots.
7. **Close:** summary or key takeaways (3 to 6 bullets that map to the outcomes), references (the book with edition, plus specs or docs you used), exit ticket.

## Writing content from book prose

- Turn a paragraph into a claim title plus 3 to 5 fragments, not into shortened sentences of the paragraph.
- Keep the book's terminology and notation; define each new term on first use.
- Put numbers on slides: thresholds, sizes, costs, timings. Students remember worked numbers.
- Move long explanations, derivations and caveats to `notes`.
- When the book is older than current practice, keep the concept and add a clearly marked "Today:" bullet or note with the current tool or standard.
- Cite every cropped figure as `Author, Ned ed., Figure X.Y, p. N` using the printed page number when the PDF page differs (check the page footer in a `--page` render).

## Quality checklist before delivering a deck

- [ ] No builder warnings; every contact sheet inspected.
- [ ] Slide count within the agreed range; no part longer than 9 content slides without a divider.
- [ ] Every content slide has a claim (title or takeaway) and at most about 60 words.
- [ ] At most three plain bullet slides in a row; each part has a visual slide.
- [ ] Every figure is complete, sharp at 1920 px, and cited with the right figure number and page.
- [ ] Running example appears in at least half of the parts.
- [ ] Title, agenda or outcomes, summary, references and exit ticket are present.
- [ ] Final output is a PDF saved inside `decks/` (e.g., `decks/N-Title.pdf`).
- [ ] All temporary/working files (`.pptx`, `.yaml`, `.lint.json`, PNGs, contact sheets, cropped figures, `WORK/`) are deleted after delivery.
