import argparse
import json
import pathlib
import sys

import pymupdf


def main():
    ap = argparse.ArgumentParser(description="Render a book region (or a whole page) to PNG for slides or inspection.")
    ap.add_argument("book")
    ap.add_argument("out")
    ap.add_argument("--page", type=int, help="1-based page number")
    ap.add_argument("--bbox", help="x0,y0,x1,y1 in PDF points")
    ap.add_argument("--fig", help="figure id from figures.json, e.g. 2.3")
    ap.add_argument("--index", help="path to figures.json written by ingest_book.py")
    ap.add_argument("--pad", type=float, default=6)
    ap.add_argument("--dpi", type=int, default=220)
    a = ap.parse_args()
    doc = pymupdf.open(a.book)
    if a.fig:
        if not a.index:
            sys.exit("--fig needs --index figures.json")
        figs = json.loads(pathlib.Path(a.index).read_text())
        hit = [f for f in figs if f["id"] == a.fig]
        if not hit:
            sys.exit(f"figure {a.fig} not in index")
        page_no, bbox = hit[0]["page"], hit[0]["region"]
    else:
        if not a.page:
            sys.exit("give --page (and optionally --bbox) or --fig with --index")
        page_no = a.page
        bbox = [float(v) for v in a.bbox.split(",")] if a.bbox else None
    page = doc[page_no - 1]
    clip = page.rect
    if bbox:
        clip = pymupdf.Rect(bbox[0] - a.pad, bbox[1] - a.pad, bbox[2] + a.pad, bbox[3] + a.pad) & page.rect
    pix = page.get_pixmap(dpi=a.dpi, clip=clip)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pix.save(out)
    print(f"{out} {pix.width}x{pix.height}px page={page_no} clip={[round(v, 1) for v in clip]}")


if __name__ == "__main__":
    main()
