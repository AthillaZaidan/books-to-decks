import argparse
import json
import pathlib
import re
import sys

import pymupdf

CAPTION = re.compile(r"^\s*(Figure|Fig\.|Gambar|Table|Tabel|Listing)\s*([0-9]+(?:[.\-][0-9]+)*)[:.\s]", re.I)
SKIP_TITLES = re.compile(r"^(cover|title page|copyright|contents|table of contents|dedication|acknowledg|index|bibliography|references|about the author|praise|brief contents|foreword|preface)", re.I)


def slug(text, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:n].strip("-") or "part"


def units_from_toc(doc, level):
    toc = doc.get_toc(simple=True)
    if not toc:
        return []
    entries = [(lv, t.strip(), max(1, p)) for lv, t, p in toc if p > 0]
    top = [e for e in entries if e[0] == level]
    units = []
    for i, (lv, title, start) in enumerate(top):
        nxt = next((e[2] for e in entries if e[0] <= level and e[2] > start), None)
        end = (nxt - 1) if nxt else doc.page_count
        if i + 1 < len(top):
            end = min(end, max(start, top[i + 1][2] - 1))
        subs = [(t, p) for lv2, t, p in entries if lv2 == level + 1 and start <= p <= end]
        units.append({"title": title, "start": start, "end": max(start, end), "subsections": subs})
    return units


def units_by_chunks(doc, size):
    units = []
    for s in range(1, doc.page_count + 1, size):
        units.append({"title": f"Pages {s}-{min(doc.page_count, s + size - 1)}", "start": s, "end": min(doc.page_count, s + size - 1), "subsections": []})
    return units


def page_text(page):
    blocks = page.get_text("blocks", sort=True)
    return "\n".join(b[4].strip() for b in blocks if b[6] == 0 and b[4].strip())


def graphics_rects(page):
    rects = []
    for info in page.get_image_info():
        r = pymupdf.Rect(info["bbox"])
        if r.width > 20 and r.height > 20:
            rects.append(r)
    try:
        for d in page.get_drawings():
            r = d["rect"]
            if r.width > 4 or r.height > 4:
                rects.append(pymupdf.Rect(r))
    except Exception:
        pass
    return rects


def is_paragraph(rect, text, page):
    return len(text) > 120 and rect.width > page.rect.width * 0.4


def overlaps_x(a, b, slack=0):
    return a.x0 < b.x1 + slack and b.x0 < a.x1 + slack


PAGE_NO = re.compile(r"(^|\s)\d{1,4}(\s|$)")


def content_limits(page, blocks):
    ordered = sorted(blocks, key=lambda b: b[1])
    top, bottom = page.rect.y0, page.rect.y1
    if ordered:
        first, last = ordered[0], ordered[-1]
        if len(first[4].strip()) <= 90 and PAGE_NO.search(first[4]):
            top = first[3] + 2
        if len(last[4].strip()) <= 90 and PAGE_NO.search(last[4]) and last[1] > page.rect.height * 0.8:
            bottom = last[1] - 2
    return top, bottom


def figure_region(page, cap, blocks, gfx, is_table):
    ctop, cbottom = content_limits(page, blocks)
    blocks = [b for b in blocks if b[1] >= ctop - 1 and b[3] <= cbottom + 1]
    gfx = [r for r in gfx if r.y0 >= ctop - 1 and r.y1 <= cbottom + 1 and r.x0 >= page.rect.x0 and r.x1 <= page.rect.x1]
    margin = 0
    rects = [(pymupdf.Rect(b[:4]), b[4]) for b in blocks]
    if is_table:
        top = cap.y1 + 1
        below = [r for r, t in rects if r.y0 >= cap.y1 + 2 and is_paragraph(r, t, page) and overlaps_x(r, cap)]
        bottom = min((r.y0 for r in below), default=cbottom - margin)
    else:
        bottom = cap.y0 - 1
        above = [r for r, t in rects if r.y1 <= cap.y0 - 2 and is_paragraph(r, t, page) and overlaps_x(r, cap)]
        top = max((r.y1 for r in above), default=ctop + margin)
    band = pymupdf.Rect(page.rect.x0, top - 2, page.rect.x1, bottom + 2)
    members = [r for r in gfx if band.contains(r)]
    side = [r for r in gfx if r.y0 < cap.y1 and r.y1 > cap.y0 and not overlaps_x(r, cap)]
    if side and (not members or sum(r.get_area() for r in side) > sum(r.get_area() for r in members)):
        region = pymupdf.Rect(side[0])
        for r in side[1:]:
            region |= r
        return region, top, bottom
    if not members:
        return None, top, bottom
    for r, t in rects:
        if band.contains(r) and len(t) <= 120 and not CAPTION.match(t) and overlaps_x(r, cap, 60):
            members.append(r)
    region = pymupdf.Rect(members[0])
    for r in members[1:]:
        region |= r
    return region, top, bottom


def find_figures(doc, start, end):
    figs = []
    for pno in range(start, end + 1):
        page = doc[pno - 1]
        blocks = [b for b in page.get_text("blocks", sort=True) if b[6] == 0]
        gfx = graphics_rects(page)
        for b in blocks:
            m = CAPTION.match(b[4])
            if not m:
                continue
            kind = m.group(1).lower()
            cap = pymupdf.Rect(b[:4])
            caption = " ".join(b[4].split())[:300]
            is_table = kind.startswith("tab")
            region, top, bottom = figure_region(page, cap, blocks, gfx, is_table)
            if region is None or region.height < 20:
                region = pymupdf.Rect(cap.x0 - 10, top + 2, cap.x1 + 10, bottom - 2)
                guess = "text-gap"
            else:
                guess = "graphics"
            figs.append({
                "id": m.group(2).replace("-", "."),
                "kind": "table" if is_table else ("listing" if kind.startswith("list") else "figure"),
                "page": pno,
                "caption": caption,
                "region": [round(v, 1) for v in region],
                "caption_bbox": [round(v, 1) for v in cap],
                "region_source": guess,
            })
    return figs


def estimate_slides(words, nsubs, nfigs):
    return int(round(6 + 1.3 * nsubs + 0.5 * nfigs + words / 650))


def group_decks(units, target, lo, hi):
    decks, cur = [], []
    for u in units:
        est = u["est_slides"]
        if est > hi and u["subsections"]:
            if cur:
                decks.append(cur)
                cur = []
            parts = max(2, round(est / target))
            decks.extend([[{**u, "part": f"{k + 1}/{parts}"}] for k in range(parts)])
            continue
        total = sum(x["est_slides"] for x in cur)
        if cur and total + est > hi:
            decks.append(cur)
            cur = []
        cur.append(u)
        if sum(x["est_slides"] for x in cur) >= lo:
            decks.append(cur)
            cur = []
    if cur:
        if decks and sum(x["est_slides"] for x in cur) < lo / 2 and "part" not in decks[-1][-1]:
            decks[-1].extend(cur)
        else:
            decks.append(cur)
    return decks


def main():
    ap = argparse.ArgumentParser(description="Split a book into chapter text, a figure index and a proposed deck split.")
    ap.add_argument("book", help="PDF or EPUB")
    ap.add_argument("workdir")
    ap.add_argument("--level", type=int, default=1, help="TOC level that counts as a chapter")
    ap.add_argument("--chunk", type=int, default=25, help="pages per unit when the book has no TOC")
    ap.add_argument("--target", type=int, default=45, help="target slides per deck")
    ap.add_argument("--min", type=int, default=30, dest="lo")
    ap.add_argument("--max", type=int, default=60, dest="hi")
    ap.add_argument("--keep-front", action="store_true", help="keep preface, index, references and similar units")
    a = ap.parse_args()

    doc = pymupdf.open(a.book)
    work = pathlib.Path(a.workdir)
    (work / "chapters").mkdir(parents=True, exist_ok=True)
    units = units_from_toc(doc, a.level) or units_by_chunks(doc, a.chunk)
    if not a.keep_front:
        units = [u for u in units if not SKIP_TITLES.match(u["title"])]
    all_figs = []
    for i, u in enumerate(units, start=1):
        text = []
        for pno in range(u["start"], u["end"] + 1):
            text.append(f"\n<!-- page {pno} -->\n" + page_text(doc[pno - 1]))
        body = "\n".join(text)
        figs = find_figures(doc, u["start"], u["end"])
        for f in figs:
            f["unit"] = i
        all_figs.extend(figs)
        words = len(body.split())
        u.update({
            "n": i,
            "words": words,
            "figures": len([f for f in figs if f["kind"] == "figure"]),
            "tables": len([f for f in figs if f["kind"] == "table"]),
        })
        u["est_slides"] = estimate_slides(words, len(u["subsections"]), u["figures"] + u["tables"])
        name = f"{i:02d}-{slug(u['title'])}.md"
        u["file"] = f"chapters/{name}"
        head = [f"# {u['title']}", f"pages {u['start']}-{u['end']} · {words} words · {u['figures']} figures · {u['tables']} tables", ""]
        if u["subsections"]:
            head.append("## Sections")
            head += [f"- {t} (p. {p})" for t, p in u["subsections"]]
            head.append("")
        if figs:
            head.append("## Figures and tables")
            head += [f"- {f['kind']} {f['id']} (p. {f['page']}): {f['caption'][:140]}" for f in figs]
            head.append("")
        (work / "chapters" / name).write_text("\n".join(head) + "\n## Text\n" + body)

    decks = group_decks(units, a.target, a.lo, a.hi)
    meta = doc.metadata or {}
    summary = {
        "book": str(pathlib.Path(a.book).resolve()),
        "title": meta.get("title") or pathlib.Path(a.book).stem,
        "author": meta.get("author", ""),
        "pages": doc.page_count,
        "units": [{k: v for k, v in u.items()} for u in units],
        "proposed_decks": [
            {
                "deck": k + 1,
                "units": [u["n"] for u in d],
                "part": d[0].get("part"),
                "title": d[0]["title"] if len(d) == 1 else " + ".join(x["title"] for x in d),
                "pages": f"{d[0]['start']}-{d[-1]['end']}",
                "est_slides": round(d[0]["est_slides"] / int(d[0]["part"].split("/")[1])) if d[0].get("part") else sum(x["est_slides"] for x in d),
            }
            for k, d in enumerate(decks)
        ],
    }
    (work / "book.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    (work / "figures.json").write_text(json.dumps(all_figs, indent=2, ensure_ascii=False))

    lines = [f"# {summary['title']}", f"{summary['author']} · {doc.page_count} pages · {len(units)} units · {len(all_figs)} captioned figures/tables", "", "## Units", "", "| # | Unit | Pages | Words | Sections | Fig | Tab | Est. slides |", "|---|---|---|---|---|---|---|---|"]
    for u in units:
        lines.append(f"| {u['n']} | {u['title']} | {u['start']}-{u['end']} | {u['words']} | {len(u['subsections'])} | {u['figures']} | {u['tables']} | {u['est_slides']} |")
    lines += ["", f"## Proposed decks (target {a.target}, range {a.lo}-{a.hi} slides)", "", "| Deck | Units | Pages | Est. slides | Title |", "|---|---|---|---|---|"]
    for d in summary["proposed_decks"]:
        part = f" (part {d['part']})" if d["part"] else ""
        lines.append(f"| {d['deck']} | {', '.join(map(str, d['units']))}{part} | {d['pages']} | {d['est_slides']} | {d['title'][:80]} |")
    (work / "outline.md").write_text("\n".join(lines) + "\n")
    print((work / "outline.md").read_text())
    print(f"wrote {work / 'book.json'}, {work / 'figures.json'}, {len(units)} chapter files in {work / 'chapters'}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: ingest_book.py <book.pdf|epub> <workdir> [--level 1] [--target 45]")
        sys.exit(2)
    main()
