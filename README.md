# books-to-decks

A Claude Code skill (`book-to-decks`) that turns a thick textbook (PDF or EPUB) into a series of
separate 16:9 lecture decks in the IF3110 PPT-WBD house style: ITB blue title bar, Roboto Condensed,
native-shape diagrams, cited book figures, takeaway lines, think and lab slides.

Each deck is described by a YAML spec and built into an editable `.pptx`, then previewed as PDF and
1920x1080 PNGs.

## Install

```
git clone https://github.com/AthillaZaidan/books-to-decks.git
cd books-to-decks
./install.sh
```

`install.sh` symlinks the repo into `~/.claude/skills/book-to-decks` (override with `CLAUDE_SKILLS_DIR`),
installs the Python dependencies from `requirements.txt` (override the interpreter with `PYTHON`),
and copies the bundled fonts to the user font directory.

Optional tools:

- `pdflatex` (or TinyTeX at `~/Library/TinyTeX`) for display equations. Without it equations fall back to matplotlib mathtext.
- LibreOffice, used only by `render_preview.py` for PDF and PNG previews.

Verify with `scripts/smoke_test.sh`, which builds `examples/showcase.yaml` and expects no layout warnings.

## Use

Ask Claude something like "bikin PPT dari buku ini, pecah per materi". The skill follows
[SKILL.md](SKILL.md): ingest and plan the split (stop for approval), then write, build and review one
deck at a time.

## Layout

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
| `fonts/` | Roboto Condensed and Roboto Mono (OFL) |

## License

Code: MIT, see [LICENSE](LICENSE). Fonts: SIL OFL 1.1, see [fonts/OFL.txt](fonts/OFL.txt).
