# Demo

Everything below was generated from [`examples/showcase.yaml`](../examples/showcase.yaml) with no manual
editing of the slides. The deck is only a sample of the layouts; the content is illustrative.

Download the results: [showcase.pptx](demo/showcase.pptx) (editable) and [showcase.pdf](demo/showcase.pdf).

![All 25 slides of the showcase deck](demo/contact-sheet.jpg)

## What the builder produces

| Native-shape mapping | Flow diagram |
| --- | --- |
| ![mapping](demo/mapping.jpg) | ![flow](demo/flow.jpg) |

| Code with wrong and right versions | Lab slide with commands and a prediction box |
| --- | --- |
| ![code](demo/code.jpg) | ![lab](demo/lab.jpg) |

| Equation rendered with LaTeX | Title slide |
| --- | --- |
| ![equation](demo/equation.jpg) | ![title](demo/title.jpg) |

Diagrams are real PowerPoint shapes and text, so they stay editable. Only equations and cited book figures are images.

## A session end to end (illustrative)

```
you     > bikin PDF slide dari buku ini, pecah per materi: ~/Books/distributed-systems.pdf
claude  > Before I start, what language should the decks be written in (e.g., English or Indonesian)?
          Also let me know any course code/name, institution, date, or target slide count if you want them set.
you     > English, CS301 Distributed Systems
claude  > (runs ingest_book.py into .work/) Proposed split, 12 decks:
          | # | Deck                  | Chapters | Pages    | ~Slides | Running example   |
          | 1 | Why distributed       | 1        | 1-28     | 38      | ticket shop       |
          | 2 | Time and ordering     | 2-3      | 29-96    | 52      | chat messages     |
          | ...                                                                        |
          Skipped: preface, appendices. OK to proceed?
you     > ok, mulai dari deck 2
claude  > (reads the chapters, writes brief + spec, crops cited figures, builds, previews,
          checks every contact sheet, fixes overfull slides, exports PDF to decks/, deletes .work/)
          Done: decks/02-Time-and-Ordering.pdf, 47 slides, 5 parts, 4 figures cited
          (Author, 2nd ed., Figure 3.2, p. 71 ...). Unsure about: slide 31 example is added, marked in notes.
          All intermediate files (.pptx, .yaml, .lint.json, PNGs, contact sheets, cropped figures) removed.
```

## Try it yourself without a book

```
scripts/smoke_test.sh
python scripts/build_deck.py examples/showcase.yaml out/showcase.pptx
python scripts/render_preview.py out/showcase.pptx --pages
```

The last command needs LibreOffice and writes `out/showcase.pdf`, contact sheets and one 1920x1080 PNG per slide.
Edit the YAML, rebuild, and look at the result; the builder prints a warning when text still overflows at its minimum size.

## Rebuild an existing deck

Tell Claude to convert an old PDF or PPTX into this style. It asks for the desired language first, extracts the text
and images, writes a spec slide by slide, keeps the slide order unless you ask for restructuring, outputs only the
final PDF to `decks/`, and deletes all leftover working files.
