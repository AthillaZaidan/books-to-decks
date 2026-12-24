---
name: book-to-decks
description: Turns a thick textbook (PDF or EPUB) into a series of separate lecture decks in a clean blue-bar academic house style (blue title bar, Roboto Condensed, native-shape diagrams, cited book figures, takeaway lines, think/lab slides). Splits the book into deck-sized units, writes one YAML spec per deck, renders via editable 16:9 intermediate slides to polished PDFs in decks/, and deletes all leftover working files. Use when the user wants slides made from a book or long document, asks to "bikin PPT dari buku", "bikin PDF slide dari buku", "pecah buku jadi slide per materi", "buat slide kuliah dari textbook", wants lecture decks in a consistent course-slide format, or wants one existing deck rebuilt in this style.
---

# Book to lecture decks

Turn one long book into N short lecture deck PDFs in a clean academic house style.
Everything visual is produced by code: a YAML spec per deck goes through `scripts/build_deck.py` and `scripts/render_preview.py` to produce a verified PDF in `decks/`.

Read before writing any spec:
- [style-guide.md](style-guide.md): what the decks look like and how they are written.
- [layouts.md](layouts.md): the spec format and every layout, with examples.
- [splitting.md](splitting.md): how to cut a book into decks and plan each deck.
- [examples/showcase.yaml](examples/showcase.yaml): a working spec that uses every layout.

Python: any Python 3.10+ with `requirements.txt` installed (`python3`, or your conda base). Scripts live in `~/.claude/skills/book-to-decks/scripts/` (below: `$SK`).

## Setup check (once per machine)

1. `python -c "import pptx, pymupdf, yaml, pygments, PIL"`; install anything missing with pip into conda base.
2. Fonts: `$SK/../fonts/` holds static Roboto Condensed and Roboto Mono (OFL). Copy them to `~/Library/Fonts/` (macOS) or `~/.local/share/fonts/` (Linux) if `fc-list`/Font Book lacks them. The builder measures text with these files; without them fitting is approximate.
3. LaTeX for equations: `pdflatex` on PATH, or TinyTeX at `~/Library/TinyTeX`, with amsmath, amssymb, bm, xcolor.
   Check with `python $SK/texmath.py '\frac{a}{b}'`: it prints a PNG path and `pdflatex`. If it prints `mathtext`, LaTeX was not found;
   ask the user before installing TinyTeX (`curl -sL https://yihui.org/tinytex/install-bin-unix.sh | sh`). Until then display
   equations fall back to matplotlib mathtext with a warning.
4. LibreOffice (`soffice` / `libreoffice` on PATH, or `/Applications/LibreOffice.app` on macOS) is **required** to export the final PDF and render previews. The preview script loads the bundled fonts into a temporary LibreOffice profile, so PDFs and previews match the real typeface.

## Workflow

### Phase 1: ask, ingest, and plan (stop for approval)

1. **Always ask what language to use before starting.** Do not assume a default language (even if the user wrote the prompt in English or Indonesian)—explicitly ask which language the decks should be written in before building any deck.
2. In the same message, ask only what else you cannot infer: course code and name, institution, slide date, target deck count or slides per deck, and chrome (`classic` default). Generic defaults are in [style-guide.md](style-guide.md).
3. Run `python $SK/ingest_book.py BOOK WORK [--level 1] [--target 45]` (use a temporary working directory `WORK`, e.g., `.work/`, which will be deleted after all decks are done). It writes:
   - `WORK/outline.md`: units (chapters) with pages, words, sections, figures, estimated slides, and a proposed deck split.
   - `WORK/chapters/NN-*.md`: chapter text with `<!-- page N -->` markers, section list and figure list.
   - `WORK/figures.json`: every captioned figure/table with page and a guessed crop region.
   - `WORK/book.json`: the same data as JSON.
4. Review the proposed split with [splitting.md](splitting.md) rules (drop front matter and appendices unless asked, merge tiny chapters, split chapters over ~60 slides by sections). Present a table: deck number, deck title, book chapters and pages, estimated slides, running example. Wait for the user's OK (and confirmed language) before writing decks.

### Phase 2: one deck at a time

For each approved deck:

1. **Read the source.** Read the chapter file(s) in chunks (use the page markers). Note definitions, mechanisms, worked examples, numbers, figures worth reusing, and the book's own running example.
2. **Write a deck brief** under a top-level `brief:` key in the spec (the builder ignores it): 3 to 7 learning outcomes, 3 to 7 parts, one running example used across parts, which figures to cite, where think/exercise slides go.
3. **Crop figures** you will cite: `python $SK/crop_figure.py BOOK WORK/decks/NN/fig/F.png --fig 2.3 --index WORK/figures.json`. The region is a guess. Open the PNG with Read and check it shows the whole figure without the caption, page header or body text. If not, find better coordinates with `--page P` (renders the full page) and re-crop with `--page P --bbox x0,y0,x1,y1`. Prefer redrawing a simple figure as a native `flow`, `steps`, `mapping` or `table` slide; reuse a book figure only when it carries real information (plots, annotated screenshots, dense diagrams).
4. **Write the spec** `WORK/decks/NN-Title.yaml` in the user's chosen language, following [style-guide.md](style-guide.md) (deck skeleton, title phrasing, density, takeaways, citations) and [layouts.md](layouts.md) (fields).
5. **Build and preview (into temporary folder):**
   ```bash
   python $SK/build_deck.py WORK/decks/NN-Title.yaml WORK/out/NN-Title.pptx
   python $SK/render_preview.py WORK/out/NN-Title.pptx --pages
   ```
   The builder prints layout warnings (text that hit its minimum size and still overflows, oversized code, missing images) and writes `WORK/out/NN-Title.lint.json`. The preview writes `WORK/out/NN-Title.pdf`, contact sheets `WORK/out/NN-Title.sheetK.jpg`, and one 1920x1080 PNG per slide.
6. **Look at every contact sheet** with Read. Fix in the spec, not in PowerPoint: split overfull slides, shorten bullets, change layout, re-crop figures. Rebuild until there are no warnings and nothing looks crowded, empty or repetitive. Zoom into single PNGs for anything doubtful.
7. **Publish PDF only to `decks/`.** Ensure `decks/` exists, copy/move only the final PDF to `decks/N-Title.pdf` (for example `decks/12-Transformers.pdf`), numbered in course order.
   ```bash
   mkdir -p decks
   mv WORK/out/NN-Title.pdf decks/N-Title.pdf
   ```
8. Report the deck: path to `decks/N-Title.pdf`, slide count, parts, figures cited, and any content you were unsure about.

### Phase 3: clean up and wrap up

1. **Delete all leftover working files.** Remove `WORK/` and any temporary build artifacts (`.pptx`, `.yaml`, `.lint.json`, `.sheet*.jpg`, `*-png/` directories, cropped figure folders, chapter dumps, `book.json`, `figures.json`, `outline.md`, etc.) so that **only PDF files inside `decks/`** remain as generated output. Never delete the user's original input book or unrelated repository files.
2. List all delivered PDFs in `decks/` with slide counts and the book pages each covers. Mention chapters you skipped and why. Confirm that all temporary working files have been removed.

## Rules that matter most

- **Always ask for the language first.** Before ingesting or generating any deck, confirm the output language with the user.
- **PDF only in `decks/`, zero leftovers.** Final deliverables must be `.pdf` files inside `decks/`. Delete every `.pptx`, `.yaml`, `.lint.json`, PNG, contact sheet, cropped figure, and `WORK/` directory once finished.
- **One idea per slide, 25 to 60 words.** If a slide needs more, split it or move detail to `notes`.
- **Every content slide gets a claim.** Either the title states it ("Monoliths are not bad") or a `takeaway` line does.
- **Draw, don't paste.** Processes, architectures, life cycles and comparisons become `flow`, `steps`, `mapping`, `columns` or `table` slides with native shapes. Book figures are cited exactly as `Author, Ned ed., Figure X.Y, p. N`.
- **Variety:** no more than three plain `bullets` slides in a row; each part has at least one visual slide (diagram, figure, table, code or steps).
- **Interaction:** each deck has at least one `think` slide and ends with summary or key takeaways, references, and an exit ticket or questions slide.
- **Faithful content.** Teach what the book says. Mark additions (current tools, local context) as such in notes. Never invent figures, page numbers or quotes; check each citation against `figures.json` or the page itself.
- **Never hand-place coordinates.** Pick a layout; the builder sizes and fits text. If a layout cannot express something, use `figure` with an image you render (matplotlib for charts) rather than tweaking positions.
- **Code** is short (at most about 15 lines per block), in the topic's appropriate language, and marks wrong and right versions with `// ✗` and `// ✓` comments.

## Rebuilding or restyling an existing deck

To convert an old deck (PDF/PPTX) into this style, ask for the desired language first, extract its text with PyMuPDF (`page.get_text()`), write a spec slide by slide, and crop its images with `crop_figure.py --page P --bbox ...`. Keep slide order unless the user asks for restructuring. Export only the final PDF to `decks/` and delete all intermediate files afterward.
