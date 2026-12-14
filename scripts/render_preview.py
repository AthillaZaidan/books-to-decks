import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile

import pymupdf
from PIL import Image, ImageDraw

FONT_DIR = pathlib.Path(__file__).resolve().parent.parent / "fonts"
SOFFICE_CANDIDATES = [
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "soffice",
    "libreoffice",
]


def soffice():
    for c in SOFFICE_CANDIDATES:
        if pathlib.Path(c).exists() or shutil.which(c):
            return c
    sys.exit("LibreOffice not found. Install it (brew install --cask libreoffice) to render previews.")


def to_pdf(pptx, outdir):
    profile = pathlib.Path(tempfile.mkdtemp(prefix="lo_profile_"))
    fonts = profile / "user" / "fonts"
    fonts.mkdir(parents=True)
    for ttf in FONT_DIR.glob("*.ttf"):
        shutil.copy(ttf, fonts / ttf.name)
    cmd = [
        soffice(),
        f"-env:UserInstallation=file://{profile}",
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(outdir),
        str(pptx),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    shutil.rmtree(profile, ignore_errors=True)
    pdf = outdir / (pptx.stem + ".pdf")
    if not pdf.exists():
        sys.exit(f"conversion failed for {pptx}")
    return pdf


def render(pdf, outdir, width, pages_dir, sheet_cols):
    doc = pymupdf.open(pdf)
    zoom = width / doc[0].rect.width
    thumbs = []
    if pages_dir:
        pages_dir.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        if pages_dir:
            img.save(pages_dir / f"slide-{i:03d}.png")
        t = img.resize((480, int(480 * img.height / img.width)))
        ImageDraw.Draw(t).text((6, 4), str(i), fill=(220, 30, 30))
        thumbs.append(t)
    sheets = []
    per = sheet_cols * 6
    for k in range(0, len(thumbs), per):
        part = thumbs[k : k + per]
        tw, th = part[0].size
        rows = (len(part) + sheet_cols - 1) // sheet_cols
        sheet = Image.new("RGB", (sheet_cols * (tw + 6), rows * (th + 6)), (140, 140, 140))
        for j, t in enumerate(part):
            sheet.paste(t, ((j % sheet_cols) * (tw + 6), (j // sheet_cols) * (th + 6)))
        path = outdir / f"{pdf.stem}.sheet{k // per + 1}.jpg"
        sheet.save(path, quality=85)
        sheets.append(path)
    return len(doc), sheets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--outdir")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--pages", action="store_true", help="also write one PNG per slide at --width")
    ap.add_argument("--cols", type=int, default=4)
    a = ap.parse_args()
    pptx = pathlib.Path(a.pptx).resolve()
    outdir = pathlib.Path(a.outdir).resolve() if a.outdir else pptx.parent
    outdir.mkdir(parents=True, exist_ok=True)
    pdf = to_pdf(pptx, outdir)
    n, sheets = render(pdf, outdir, a.width, outdir / f"{pptx.stem}-png" if a.pages else None, a.cols)
    print(f"pdf: {pdf}")
    print(f"slides: {n}")
    for s in sheets:
        print(f"sheet: {s}")
    if a.pages:
        print(f"pngs: {outdir / (pptx.stem + '-png')} ({a.width}px wide)")


if __name__ == "__main__":
    main()
