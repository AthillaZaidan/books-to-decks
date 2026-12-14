# Bundled fonts

Roboto Condensed and Roboto Mono (static Regular and Bold), by The Roboto Project Authors.
Licensed under the SIL Open Font License 1.1, see [OFL.txt](OFL.txt).

The builder measures text with these files, and `render_preview.py` loads them into a temporary
LibreOffice profile so previews use the real typeface. `install.sh` copies them to `~/Library/Fonts/`
on macOS or `~/.local/share/fonts/` on Linux.
