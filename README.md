# books-to-decks

A [Claude Code](https://claude.com/claude-code) skill that turns a thick textbook (PDF or EPUB) into a
series of lecture decks, one per topic, in the IF3110 PPT-WBD house style: ITB blue title bar, Roboto
Condensed, native-shape diagrams, cited book figures, takeaway lines, think and lab slides.

![Sample output](docs/demo/contact-sheet.jpg)

See [docs/DEMO.md](docs/DEMO.md) for more samples, a sample session, and downloadable `.pptx` and `.pdf` output.

## What it does

1. **Plans.** Reads the book, finds chapters, sections and captioned figures, and proposes how to split it into
   decks (about 45 slides each). It stops and waits for your approval.
2. **Writes.** For each deck it reads the source, writes a short brief (outcomes, parts, running example) and a YAML spec.
3. **Builds.** `build_deck.py` turns the spec into an editable 16:9 `.pptx`. Text is measured and fitted, never
   hand-positioned, and layout problems are reported as warnings.
4. **Reviews.** It exports PDF and 1920x1080 PNGs, looks at every contact sheet, and fixes the spec until nothing is crowded.

You get `N-Title.pptx` and `N-Title.pdf` per deck, in course order. Book figures are cropped and cited as
`Author, Ned ed., Figure X.Y, p. N`; processes and architectures are redrawn as native shapes.

Layouts: title, section, bullets, figure, columns, table, code, points, steps, cards, flow, mapping, statement,
think, lab, equation and summary. See [layouts.md](layouts.md).

## Install

Requirements: Claude Code, Python 3.10+, macOS or Linux.

```
git clone https://github.com/AthillaZaidan/books-to-decks.git
cd books-to-decks
./install.sh
```

Or clone straight into the skills folder and run the script there:

```
git clone https://github.com/AthillaZaidan/books-to-decks.git ~/.claude/skills/book-to-decks
~/.claude/skills/book-to-decks/install.sh
```

`install.sh` does four things:

- links the repo to `~/.claude/skills/book-to-decks` (set `CLAUDE_SKILLS_DIR` to change the location);
- installs `requirements.txt` with `python3 -m pip` (set `PYTHON` to use another interpreter, for example conda);
- copies the bundled fonts to `~/Library/Fonts` (macOS) or `~/.local/share/fonts` (Linux);
- checks that the imports work and warns when `pdflatex` or LibreOffice is missing.

Then restart Claude Code and check the skill is listed. Verify the toolchain with `scripts/smoke_test.sh`.

Update later with `git pull` inside the clone.

Optional tools:

| Tool | Needed for | Without it |
| --- | --- | --- |
| `pdflatex` or TinyTeX | display equations | falls back to matplotlib mathtext |
| LibreOffice | PDF and PNG previews | no preview, the `.pptx` still builds |

## Use

Open Claude Code and ask, in English or Indonesian:

- "bikin PPT dari buku ini, pecah per materi" (attach or name the PDF or EPUB)
- "make lecture decks from this textbook, one per chapter group"
- "rebuild this old deck in the PPT-WBD style"

Claude asks only what it cannot infer (course code and name, language, date, deck count). The workflow is in
[SKILL.md](SKILL.md).

To use another course or look, edit the defaults in [style-guide.md](style-guide.md) and the header of your spec
(`course`, `institution`, `footer`, `date`, `chrome`).

## Repository layout

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Entry point and workflow read by Claude |
| `style-guide.md` | What the house style looks like and how decks are written |
| `layouts.md` | Spec format and every layout with examples |
| `splitting.md` | How to cut a book into decks |
| `examples/showcase.yaml` | Working spec that uses every layout |
| `scripts/ingest_book.py` | Book to `outline.md`, chapter text, `figures.json` |
| `scripts/crop_figure.py` | Crop a cited figure or page region to PNG |
| `scripts/build_deck.py` | YAML spec to `.pptx` with text fitting and lint output |
| `scripts/texmath.py` | LaTeX equation to PNG |
| `scripts/render_preview.py` | `.pptx` to PDF, contact sheets and per-slide PNGs |
| `scripts/smoke_test.sh` | Builds the showcase and expects no layout warnings |
| `fonts/` | Roboto Condensed and Roboto Mono (OFL) |
| `docs/` | Demo page and sample output |

## License

Code: MIT, see [LICENSE](LICENSE). Fonts: SIL OFL 1.1, see [fonts/OFL.txt](fonts/OFL.txt).
