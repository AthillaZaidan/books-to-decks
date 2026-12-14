# PPT-WBD style guide

Derived from the 23 IF3110 decks (936 slides, about 54k words, 58 words per slide on average) in
`~/Documents/IF-ITB/Semester-5/WBD/PPT-WBD`. All measurements are in the original 960x540 pt frame
(13.33x7.5 in, 16:9). Exports are rendered at 1920x1080 px (2 px per pt).

## Three generations of the template

| Generation | Decks | Look | Use? |
|---|---|---|---|
| Legacy | 1 Intro, 2 Internet App | White, ITB logo on title, thin navy bar at the bottom, small blue titles | No |
| Classic | 3 to 14, 19, 20, 22, 23 | Blue title bar 72 pt high, title about 44 pt, square blue bullets, large grey body text | Yes, default chrome |
| Modern | 15 to 18, 21 | Classic chrome or a slimmer 49 pt bar, plus components: light panels, solid blue nodes, numbered dividers, takeaway line, tip boxes, think/lab slides | Yes, all components |

The builder's `classic` chrome is the default and combines classic chrome with modern components (as in 21 Web Security).
`compact` reproduces the 49 pt bar of 18 Microservices.

## Design tokens

| Token | Hex | Where |
|---|---|---|
| blue | `#2F5597` | title bar, full-bleed title/section/think slides, bullets, headings, solid nodes, takeaway text |
| blue_soft | `#E8EEF7` | panels, light diagram nodes (`#E8EEF6` with `#315795` border) |
| blue_card | `#EEF3FA` | step and card fills |
| body | `#595959` | classic body text and footer |
| strong | `#262626` | card body, table body |
| ink | `#1F2A44` | modern body text inside panels |
| muted | `#6B7689` | kicker labels, subtitles, compact footer |
| pale | `#C9D6EE` | kicker text and rules on blue slides |
| alert | `#C0392B` | "pain" boxes, wrong approach, failure states |
| ok | `#1A7F37` | right approach, success states |
| tip / tip_ink | `#FFF2CC` / `#9C6500` | tip box and its label |
| code_bg / code_line | `#F6F8FA` / `#D0D7DE` | light code block (GitHub light palette for syntax) |
| dark_bg / dark_ink | `#1F2A3C` / `#E8EEF7` | terminal commands in lab slides |
| table rows | header `#2F5597`, rows `#E9EBF5` / `#CFD5EA` | Office "Medium Style 2, Accent 1" look |

Typography: Roboto Condensed everywhere (Regular and Bold), Roboto Mono for code (the originals used Courier New).

| Element | Size (pt) | Weight / colour |
|---|---|---|
| Title slide title | 60 to 64 | Bold, white |
| Title slide meta (course, school, institute) | 27 to 30 | Regular, white |
| Section divider title | 40 | Regular, white; number "01" 18 bold top-left; subtitle 18 |
| Content title (classic) | 44, shrinks to fit one line | Regular, white, x = 58 |
| Content title (compact) | 24 | Regular, white, x = 36 |
| Classic bullets | 27 to 32, shrinks | Regular `#595959`, bullet `▪` in blue, **bold** key terms |
| Panel bullets | 15 to 18 | `#1F2A44`, bullet `•` |
| Takeaway line | 18 to 22 | Bold blue, one sentence, at y ≈ 460 |
| Figure explanation | 21 | Regular `#595959` under the figure |
| Citation | 11 to 13 | Regular `#595959` at the bottom |
| Kicker / small caps labels | 12 to 16 | Bold, uppercase, letter-spaced feel |
| Footer | 12 (classic) / 9.8 (compact) | date left, `IF3110/<Topic>` centre, page number right |

## Slide anatomy

- **Title slide:** full blue, bold title, then course, school and institute lines. No footer.
- **Section divider:** full blue. Three variants seen: numbered ("01" + title + one-line subtitle, decks 16 to 18),
  repeated deck title with "Layer N :" and a one-sentence goal (10 REST API, mirrors the book's parts),
  and "Part N: Name" (19, 20, 22). Use numbered dividers by default; use the "Layer/Part" form when the book has explicit parts.
- **Content slide:** title bar, content area from y ≈ 94 to 492, footer at y ≈ 508.
  Bottom extras stack upward: citation (lowest), takeaway, tip box or banner.
- **Think slide:** full blue, kicker ("EXPERIMENT 1 · THINK"), big bold question, follow-up behind a pale rule, white pill "Discuss in pairs · 2 min".
- **Lab slide:** kicker in the bar ("EXPERIMENT 1 · RUN"), numbered steps with dark terminal blocks on the left, a "Predict" panel with a dashed answer box on the right, "Lecture link" back-reference.

## How the decks are written

**Language and voice.** English, plain and direct, present tense, second person in instructions ("Send one request and feel the wait").
Indonesian context appears where it matters (UU PDP, Jakarta users, campus examples).

**Titles.**
- Short, sentence case: "Why percentiles matter more than averages", "Cache invalidation: the hardest problem".
- Modern decks state a claim or ask a question: "Monoliths are not bad", "When the 'why' did not hold", "Should you use microservices?".
- Patterns: "X vs Y", "X: subtitle", "Layer N: ...", "Part N · Name", "[DEMO n] ...", "Case study: ...", "Worked example: ...".
- Repeated titles with "(1)", "(2)" or "– cont'd" are legacy; prefer a distinct claim per slide.

**Bullets.** At most 6 per slide and 2 levels. Fragments of 6 to 14 words. Bold the one key term per bullet.
A lead line without a bullet ("This creates problems because:") introduces a list.

**Takeaways.** Most modern content slides end with one bold blue sentence that states the point:
"Isolation is a design property, not a free gift from splitting." Write it as a claim a student could quote.

**Running example.** Each deck threads one concrete scenario through every part: campus ticketing (Microservices),
library book loan (REST, from the book's own example), a 30-second report (Async), Live Block Tower (Production).
Prefer the book's own example; otherwise pick one familiar to Indonesian CS students.

**Code.** Short, runnable-looking snippets. Go on the server, JavaScript in the browser, PHP where the topic demands it.
Wrong and right side by side with `// ✗` and `// ✓`. Terminal commands in dark blocks.

**Math.** The original decks have almost none, so book decks set the rule: a formula the lecture turns on
(the definition everything else uses, a numbered equation the book keeps citing) gets its own `equation` slide,
labelled with the book's equation number and cited like a figure (`Prince, ..., eq. 12.9, p. 214`).
Symbols inside sentences, step text and table cells use inline `$...$`, never Unicode imitations such as `vₘ` or `Ω_q`.
Keep the book's notation exactly (bold vectors, the same letters), one idea per display, at most three equations per slide,
and pair each display with two or three bullets that say what each term does.

**Figures from books.** Deck 10 is the precedent for book-based decks: the book's parts became "Layer N" dividers,
figures are cropped from the book, each with a one-line explanation (21 pt) and a citation like `Lauret, 2nd ed., Figure 2.3, p. 29`.

**Interaction.** Opening question or scenario, think/predict slides mid-deck, worked examples with numbers,
"Check: spot the bottleneck" exercises, exit ticket at the end.

## Deck skeleton and size

| Deck type | Slides | Example |
|---|---|---|
| Full lecture | 35 to 55 (median about 45) | HTTP 51, REST 79 (long), Microservices 46, Security 53 |
| Short topic | 12 to 20 | GraphQL 17, WebRTC 13, WebAssembly 16, Accessibility 12 |
| Demo / lab | about 20 | Async-2 Live Demo 19 |

Lecture skeleton:

1. Title
2. Opening: references (classic decks put "Reference" on slide 2) or learning outcomes and agenda (modern decks)
3. Optional motivation: a scenario, a real incident, or "Why X?"
4. Parts 1 to N (3 to 8 parts): section divider, then 4 to 9 content slides. Definition, then mechanism, then example, then trade-offs.
5. Case study or worked example that reuses the running example
6. Summary and key takeaways
7. References and further reading
8. Exit ticket, "Questions?" or "Next session" slide

## IF3110 defaults

```yaml
deck:
  course: "IF3110 – Web-based Application Development"
  institution: ["School of Electrical Engineering and Informatics", "Institut Teknologi Bandung"]
  footer: "IF3110/<Deck topic>"
  date: "DD/MM/YYYY"
  chrome: classic
```
