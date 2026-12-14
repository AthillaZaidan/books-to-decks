#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skills_dir="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
python_bin="${PYTHON:-python3}"

case "$(uname -s)" in
  Darwin) font_dir="$HOME/Library/Fonts" ;;
  *) font_dir="$HOME/.local/share/fonts" ;;
esac

mkdir -p "$skills_dir"
target="$skills_dir/book-to-decks"
if [ "$(cd "$target" 2>/dev/null && pwd -P)" = "$(cd "$here" && pwd -P)" ]; then
  echo "already installed at $target"
elif [ -L "$target" ]; then
  rm "$target"
  ln -s "$here" "$target"
  echo "linked $target -> $here"
elif [ -e "$target" ]; then
  echo "$target exists and is not a symlink; move it away first" >&2
  exit 1
else
  ln -s "$here" "$target"
  echo "linked $target -> $here"
fi

"$python_bin" -m pip install -q -r "$here/requirements.txt"
echo "python dependencies installed with $python_bin"

mkdir -p "$font_dir"
cp -n "$here"/fonts/*.ttf "$font_dir"/
echo "fonts copied to $font_dir"

"$python_bin" -I -c "import pptx, pymupdf, yaml, pygments, PIL" && echo "imports ok"
command -v pdflatex >/dev/null || echo "pdflatex not found: equations fall back to mathtext"
[ -d /Applications/LibreOffice.app ] || command -v soffice >/dev/null || echo "LibreOffice not found: previews unavailable"
