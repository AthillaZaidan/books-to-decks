---
name: book-to-decks
description: Turns a thick textbook (PDF or EPUB) into a series of separate lecture decks in the IF3110 PPT-WBD house style (ITB blue title bar, Roboto Condensed, native-shape diagrams, cited book figures, takeaway lines, think/lab slides). Splits the book into deck-sized units, writes one YAML spec per deck, builds editable 16:9 .pptx files, and exports PDF and 1920x1080 PNG previews. Use when the user wants slides made from a book or long document, asks to "bikin PPT dari buku", "pecah buku jadi PPT per materi", "buat slide kuliah dari textbook", "bikin deck kayak PPT WBD", wants lecture decks in the same format as existing course slides, or wants one existing deck rebuilt in this style.
---

# Book to lecture decks

Turn one long book into N short lecture decks that look and read like the IF3110 PPT-WBD decks.
Everything visual is produced by code: a YAML spec per deck goes through `scripts/build_deck.py`.

Read before writing any spec:
- [style-guide.md](style-guide.md): what the original decks look like and how they are written.
- [layouts.md](layouts.md): the spec format and every layout, with examples.
- [splitting.md](splitting.md): how to cut a book into decks and plan each deck.
- [examples/showcase.yaml](examples/showcase.yaml): a working spec that uses every layout.

Python: any Python 3.10+ with `requirements.txt` installed (`python3`, or your conda base). Scripts live in `~/.claude/skills/book-to-decks/scripts/` (below: `$SK`).

## Setup check (once per machine)

1. `python -c "import pptx, pymupdf, yaml, pygments, PIL"`; install anything missing with pip into conda base.
2. Fonts: `$SK/../fonts/` holds static Roboto Condensed and Roboto Mono (OFL). Copy them to `~/Library/Fonts/` if `fc-list`/Font Book lacks them, so PowerPoint and Keynote show the right face. The builder measures text with these files; without them fitting is approximate.
3. LaTeX for equations: `pdflatex` on PATH, or TinyTeX at `~/Library/TinyTeX`, with amsmath, amssymb, bm, xcolor.
   Check with `python $SK/texmath.py '\frac{a}{b}'`: it prints a PNG path and `pdflatex`. If it prints `mathtext`, LaTeX was not found;
   ask the user before installing TinyTeX (`curl -sL https://yihui.org/tinytex/install-bin-unix.sh | sh`). Until then display
   equations fall back to matplotlib mathtext with a warning.
4. LibreOffice at `/Applications/LibreOffice.app` is used only for previews. The preview script loads the bundled fonts into a temporary LibreOffice profile, so previews match the real typeface.

## Workflow

### Phase 1: ingest and plan (stop for approval)

1. Ask only what you cannot infer: course code and name, language (default English like the originals), slide date, target deck count or slides per deck, chrome (`classic` default). Course defaults for IF3110 are in style-guide.md.
2. Run `python $SK/ingest_book.py BOOK WORK [--level 1] [--target 45]`. It writes:
   - `WORK/outline.md`: units (chapters) with pages, words, sections, figures, estimated slides, and a proposed deck split.
   - `WORK/chapters/NN-*.md`: chapter text with `<!-- page N -->` markers, section list and figure list.
   - `WORK/figures.json`: every captioned figure/table with page and a guessed crop region.
   - `WORK/book.json`: the same data as JSON.
3. Review the proposed split with [splitting.md](splitting.md) rules (drop front matter and appendices unless asked, merge tiny chapters, split chapters over ~60 slides by sections). Present a table: deck number, deck title, book chapters and pages, estimated slides, running example. Wait for the user's OK before writing decks.

### Phase 2: one deck at a time

For each approved deck:

1. **Read the source.** Read the chapter file(s) in chunks (use the page markers). Note definitions, mechanisms, worked examples, numbers, figures worth reusing, and the book's own running example.
2. **Write a deck brief** under a top-level `brief:` key in the spec (the builder ignores it): 3 to 7 learning outcomes, 3 to 7 parts, one running example used across parts, which figures to cite, where think/exercise slides go.
3. **Crop figures** you will cite: `python $SK/crop_figure.py BOOK WORK/decks/NN/fig/F.png --fig 2.3 --index WORK/figures.json`. The region is a guess. Open the PNG with Read and check it shows the whole figure without the caption, page header or body text. If not, find better coordinates with `--page P` (renders the full page) and re-crop with `--page P --bbox x0,y0,x1,y1`. Prefer redrawing a simple figure as a native `flow`, `steps`, `mapping` or `table` slide; reuse a book figure only when it carries real information (plots, annotated screenshots, dense diagrams).
4. **Write the spec** `WORK/decks/NN-Title.yaml` following style-guide.md (deck skeleton, title phrasing, density, takeaways, citations) and layouts.md (fields).
5. **Build and preview:**
   ```
   python $SK/build_deck.py WORK/decks/NN-Title.yaml OUT/NN-Title.pptx
   python $SK/render_preview.py OUT/NN-Title.pptx --pages
   ```
   The builder prints layout warnings (text that hit its minimum size and still overflows, oversized code, missing images) and writes `NN-Title.lint.json`. The preview writes `NN-Title.pdf`, contact sheets `NN-Title.sheetK.jpg`, and one 1920x1080 PNG per slide.
6. **Look at every contact sheet** with Read. Fix in the spec, not in PowerPoint: split overfull slides, shorten bullets, change layout, re-crop figures. Rebuild until there are no warnings and nothing looks crowded, empty or repetitive. Zoom into single PNGs for anything doubtful.
7. Report the deck: path to .pptx and .pdf, slide count, parts, figures cited, and any content you were unsure about.

Name outputs like the originals: `N-Title.pptx` and `N-Title.pdf` (for example `12-Transformers.pdf`), numbered in course order.

### Phase 3: wrap up

List all decks with slide counts and the book pages each covers. Mention chapters you skipped and why.

## Rules that matter most

- **One idea per slide, 25 to 60 words.** If a slide needs more, split it or move detail to `notes`.
- **Every content slide gets a claim.** Either the title states it ("Monoliths are not bad") or a `takeaway` line does.
- **Draw, don't paste.** Processes, architectures, life cycles and comparisons become `flow`, `steps`, `mapping`, `columns` or `table` slides with native shapes. Book figures are cited exactly as `Author, Ned ed., Figure X.Y, p. N`.
- **Variety:** no more than three plain `bullets` slides in a row; each part has at least one visual slide (diagram, figure, table, code or steps).
- **Interaction:** each deck has at least one `think` slide and ends with summary or key takeaways, references, and an exit ticket or questions slide.
- **Faithful content.** Teach what the book says. Mark additions (current tools, Indonesian context) as such in notes. Never invent figures, page numbers or quotes; check each citation against `figures.json` or the page itself.
- **Never hand-place coordinates.** Pick a layout; the builder sizes and fits text. If a layout cannot express something, use `figure` with an image you render (matplotlib for charts) rather than tweaking positions.
- **Code** is short (at most about 15 lines per block), in the course's languages (Go for server code, JavaScript for the browser), and marks wrong and right versions with `// ✗` and `// ✓` comments.

## Rebuilding or restyling an existing deck

To convert an old deck (PDF/PPTX) into this style, extract its text with PyMuPDF (`page.get_text()`), write a spec slide by slide, and crop its images with `crop_figure.py --page P --bbox ...`. Keep slide order unless the user asks for restructuring.
