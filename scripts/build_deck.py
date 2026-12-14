import json
import pathlib
import re
import sys
from functools import lru_cache

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import texmath

W, H = 960, 540
EMU_PER_PT = 12700

T = {
    "blue": "2F5597",
    "blue_soft": "E8EEF7",
    "blue_card": "EEF3FA",
    "node_line": "315795",
    "node_ink": "414750",
    "ink": "1F2A44",
    "body": "595959",
    "strong": "262626",
    "muted": "6B7689",
    "pale": "C9D6EE",
    "white": "FFFFFF",
    "alert": "C0392B",
    "alert_soft": "FDECEA",
    "ok": "1A7F37",
    "ok_soft": "E6F4EA",
    "tip": "FFF2CC",
    "tip_ink": "9C6500",
    "code_bg": "F6F8FA",
    "code_line": "D0D7DE",
    "code_ink": "1F2328",
    "dark_bg": "1F2A3C",
    "dark_ink": "E8EEF7",
    "row_a": "E9EBF5",
    "row_b": "CFD5EA",
}
SANS = "Roboto Condensed"
MONO = "Roboto Mono"

CHROME = {
    "classic": {"bar": 72, "title": 44, "title_min": 26, "title_x": 58, "foot": 12, "foot_color": "body"},
    "compact": {"bar": 49, "title": 24, "title_min": 18, "title_x": 36, "foot": 9.8, "foot_color": "muted"},
}

FONT_DIRS = [
    pathlib.Path.home() / "Library/Fonts",
    pathlib.Path("/Library/Fonts"),
    pathlib.Path("/System/Library/Fonts"),
    pathlib.Path("/usr/share/fonts"),
    pathlib.Path.home() / ".fonts",
    pathlib.Path(__file__).resolve().parent.parent / "fonts",
]


def locate_fonts(stem):
    found = {}
    for d in FONT_DIRS:
        if not d.exists():
            continue
        for p in d.rglob("*.ttf"):
            name = p.name.lower()
            if not name.startswith(stem.lower()) or "italic" in name:
                continue
            if "[wght]" in name:
                found.setdefault("var", p)
            elif name.endswith("-bold.ttf"):
                found.setdefault("bold", p)
            elif name.endswith("-regular.ttf"):
                found.setdefault("regular", p)
    return found


FONT_FILES = {"sans": locate_fonts("RobotoCondensed"), "mono": locate_fonts("RobotoMono")}
WARNINGS = []


@lru_cache(maxsize=None)
def pil_font(mono, bold, size10):
    files = FONT_FILES["mono" if mono else "sans"]
    size = size10 / 10
    if "var" in files:
        f = ImageFont.truetype(str(files["var"]), size)
        f.set_variation_by_axes([700 if bold else 400])
        return f
    key = "bold" if bold and "bold" in files else "regular"
    if key in files:
        return ImageFont.truetype(str(files[key]), size)
    return None


def text_width(text, size, bold=False, mono=False):
    f = pil_font(mono, bold, int(round(size * 10)))
    if f is None:
        return len(text) * size * (0.6 if mono else 0.47)
    return f.getlength(text)


RICH = re.compile(r"(\*\*.+?\*\*|`[^`]+`|(?<!\\)\$(?=\S)[^$`\n]+?(?<=\S)\$(?!\d))")
RICH_PLAIN = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")
SCRIPT = {"sub": "-25000", "sup": "30000"}


def runs(text, math=True):
    out = []
    for part in (RICH if math else RICH_PLAIN).split(str(text)):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append((part[2:-2], "b"))
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            out.append((part[1:-1], "c"))
        elif math and part.startswith("$") and part.endswith("$") and len(part) > 2:
            out.extend(texmath.inline(part[1:-1]))
        else:
            out.append((part.replace("\\$", "$") if math else part, "n"))
    return out


def run_size(size, st):
    if st == "c":
        return size * 0.92
    if st.rstrip("!") in SCRIPT:
        return size * 0.7
    return size


def count_lines(text, size, width, bold=False, mono=False):
    total = 0
    for chunk in str(text).split("\n"):
        words = []
        for t, st in runs(chunk, not mono):
            for w in re.split(r"([^\S\xa0]+)", t):
                if w:
                    words.append((w, st))
        lines, cur = 1, 0.0
        for w, st in words:
            sz = run_size(size, st)
            lw = text_width(w, sz, bold or st == "b" or st.endswith("!"), mono or st == "c") * 1.03
            if w.isspace():
                cur += lw
            elif cur + lw > width and cur > 0:
                lines += 1
                cur = lw
            else:
                cur += lw
        total += lines
    return total


def E(v):
    return Emu(int(round(v * EMU_PER_PT)))


def RGB(hexstr):
    return RGBColor.from_string(T.get(hexstr, hexstr))


class Ctx:
    def __init__(self, prs, deck, base):
        self.prs = prs
        self.deck = deck
        self.base = base
        self.chrome = CHROME[deck.get("chrome", "classic")]
        self.index = 0
        self.slide = None
        self.spec = None

    def warn(self, msg):
        WARNINGS.append({"slide": self.index, "title": (self.spec or {}).get("title", ""), "issue": msg})


def textbox(sl, x, y, w, h, anchor="t"):
    tb = sl.shapes.add_textbox(E(x), E(y), E(w), E(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    return tb, tf


def add_runs(p, text, size, color, bold=False, mono=False, code_color=None):
    for t, st in runs(text, not mono):
        r = p.add_run()
        r.text = t
        f = r.font
        f.size = Pt(round(size * (0.92 if st == "c" else 1), 1))
        f.bold = bold or st == "b" or st.endswith("!")
        f.name = MONO if (mono or st == "c") else SANS
        f.color.rgb = RGB(code_color if (st == "c" and code_color) else color)
        if st.rstrip("!") in SCRIPT:
            r._r.get_or_add_rPr().set("baseline", SCRIPT[st.rstrip("!")])


ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}


def set_bullet(p, char, color, marl, indent, size_pct=100):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(marl * EMU_PER_PT)))
    pPr.set("indent", str(int(-indent * EMU_PER_PT)))
    for tag in ("a:buClr", "a:buSzPct", "a:buFont", "a:buChar", "a:buNone"):
        for e in pPr.findall(qn(tag)):
            pPr.remove(e)
    if char is None:
        pPr.append(pPr.makeelement(qn("a:buNone"), {}))
        return
    clr = pPr.makeelement(qn("a:buClr"), {})
    clr.append(clr.makeelement(qn("a:srgbClr"), {"val": T.get(color, color)}))
    pPr.append(clr)
    pPr.append(pPr.makeelement(qn("a:buSzPct"), {"val": str(int(size_pct * 1000))}))
    pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def label(ctx, x, y, w, h, text, size, color, bold=False, align="l", anchor="t", min_size=None, mono=False, lh=1.2):
    min_size = min_size or max(8, size * 0.6)
    s = size
    while s > min_size and count_lines(text, s, w, bold, mono) * s * lh > h + 0.5:
        s -= 0.5
    if count_lines(text, s, w, bold, mono) * s * lh > h + 0.5:
        ctx.warn(f"text overflow at {s}pt: {str(text)[:60]}")
    _, tf = textbox(ctx.slide, x, y, w, h, anchor)
    for i, line in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[align]
        p.line_spacing = 1.0
        add_runs(p, line, s, color, bold, mono)
    return s


def shape(ctx, x, y, w, h, fill=None, line=None, lw=1.0, radius=0, dash=False, kind=None):
    k = kind or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    s = ctx.slide.shapes.add_shape(k, E(x), E(y), E(w), E(h))
    if radius and k == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.5, radius / max(1, min(w, h)))
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = RGB(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = RGB(line)
        s.line.width = Pt(lw)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        s.line.fill.background()
    style = s._element.find(qn("p:style"))
    if style is not None:
        s._element.remove(style)
    return s


def boxed_text(ctx, x, y, w, h, text, size, color, bold=False, align="c", pad=8, min_size=None, sub=None, sub_color=None, sub_bold=False):
    iw, ih = w - 2 * pad, h - 2 * pad
    s = size
    floor = min_size or max(8, size * 0.6)

    def need(sz):
        n = count_lines(text, sz, iw, bold) * sz * 1.2
        if sub:
            n += count_lines(sub, sz * 0.85, iw, sub_bold) * sz * 0.85 * 1.2 + sz * 0.2
        return n

    while s > floor and need(s) > ih + 0.5:
        s -= 0.5
    if need(s) > ih + 0.5:
        ctx.warn(f"box text overflow: {str(text)[:50]}")
    _, tf = textbox(ctx.slide, x + pad, y + pad, iw, ih, "m")
    p = tf.paragraphs[0]
    p.alignment = ALIGN[align]
    p.line_spacing = 1.0
    add_runs(p, text, s, color, bold)
    if sub:
        q = tf.add_paragraph()
        q.alignment = ALIGN[align]
        q.line_spacing = 1.0
        q.space_before = Pt(s * 0.2)
        add_runs(q, sub, s * 0.85, sub_color or color, sub_bold)
    return s


def arrow(ctx, x1, y1, x2, y2, color="blue", width=1.25, dash=False, head=True):
    c = ctx.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2))
    style = c._element.find(qn("p:style"))
    if style is not None:
        c._element.remove(style)
    c.line.color.rgb = RGB(color)
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if head:
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def pill(ctx, cx, cy, text, size=10.5, fill="blue", color="white"):
    w = text_width(text, size, True) + 16
    h = size * 1.75
    s = shape(ctx, cx - w / 2, cy - h / 2, w, h, fill=fill)
    _, tf = textbox(ctx.slide, cx - w / 2, cy - h / 2, w, h, "m")
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    add_runs(p, text, size, color, True)
    return s


def place_image(ctx, path, x, y, w, h, align="c"):
    p = pathlib.Path(path)
    if not p.is_absolute():
        p = ctx.base / p
    if not p.exists():
        ctx.warn(f"missing image {p}")
        shape(ctx, x, y, w, h, fill="code_bg", line="code_line", dash=True)
        label(ctx, x, y + h / 2 - 10, w, 20, f"missing: {p.name}", 12, "muted", align="c")
        return (x, y, w, h)
    with Image.open(p) as im:
        iw, ih = im.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2 if align == "c" else x
    dy = y + (h - dh) / 2
    ctx.slide.shapes.add_picture(str(p), E(dx), E(dy), E(dw), E(dh))
    return (dx, dy, dw, dh)


def parse_items(items):
    paras = []
    for it in items or []:
        if isinstance(it, str):
            paras.append({"text": it, "level": 0, "bullet": True})
        elif "plain" in it:
            paras.append({"text": it["plain"], "level": 0, "bullet": False})
        elif "head" in it:
            paras.append({"text": it["head"], "level": 0, "bullet": False, "bold": True})
        else:
            paras.append({"text": it.get("text", ""), "level": 0, "bullet": True})
            for sub in it.get("sub", []):
                paras.append({"text": sub, "level": 1, "bullet": True})
    return paras


def paras_height(paras, size, width, gap=0.45):
    h = 0
    for i, p in enumerate(paras):
        sz = size * (0.85 if p["level"] else 1)
        ind = (size * 1.0 if p["bullet"] else 0) + p["level"] * size * 1.1
        h += count_lines(p["text"], sz, width - ind, p.get("bold")) * sz * 1.2
        if i:
            h += sz * (gap if p["level"] == 0 else gap * 0.4)
    return h


def write_paras(ctx, x, y, w, h, paras, start, minimum, color="body", bullet="▪", bullet_color="blue", anchor="t", gap=0.45):
    s = start
    while s > minimum and paras_height(paras, s, w, gap) > h:
        s -= 0.5
    if paras_height(paras, s, w, gap) > h:
        ctx.warn(f"bullet overflow at {s}pt ({len(paras)} paragraphs)")
    _, tf = textbox(ctx.slide, x, y, w, h, anchor)
    for i, pr in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sz = s * (0.85 if pr["level"] else 1)
        p.line_spacing = 1.0
        if i:
            p.space_before = Pt(round(sz * (gap if pr["level"] == 0 else gap * 0.4), 1))
        ind = s * 1.0
        if pr["bullet"]:
            char = bullet if pr["level"] == 0 else "–"
            set_bullet(p, char, bullet_color, ind + pr["level"] * s * 1.1, ind)
        else:
            set_bullet(p, None, bullet_color, pr["level"] * s * 1.1, 0)
        add_runs(p, pr["text"], sz, color, pr.get("bold", False))
    return s


def footer(ctx, dark=False):
    c = ctx.chrome
    color = "pale" if dark else c["foot_color"]
    d = ctx.deck
    tag = d.get("footer", "")
    if ctx.deck.get("chrome", "classic") == "classic":
        if d.get("date"):
            label(ctx, 32, 506, 120, 16, d["date"], c["foot"], color)
        label(ctx, 280, 506, 400, 16, tag, c["foot"], color, align="c")
        label(ctx, 868, 506, 60, 16, str(ctx.index), c["foot"], color, align="r")
    else:
        label(ctx, 43, 508, 500, 14, tag, c["foot"], color)
        label(ctx, 850, 508, 58, 14, str(ctx.index), c["foot"], color, align="r")


def chrome(ctx, s):
    c = ctx.chrome
    sl = ctx.slide
    shape(ctx, 0, 0, W, H, fill="white")
    if s.get("kicker"):
        bar = max(84, c["bar"])
        shape(ctx, 0, 0, W, bar, fill="blue")
        label(ctx, c["title_x"], 14, 840, 16, s["kicker"].upper(), 12, "pale", bold=True)
        label(ctx, c["title_x"], 32, W - c["title_x"] - 30, 44, s.get("title", ""), 30, "white", min_size=20, anchor="m")
    else:
        bar = c["bar"]
        shape(ctx, 0, 0, W, bar, fill="blue")
        size = c["title"]
        tw = W - c["title_x"] - 30
        while size > c["title_min"] and text_width(s.get("title", ""), size) * 1.02 > tw:
            size -= 1
        label(ctx, c["title_x"], 0, tw, bar, s.get("title", ""), size, "white", anchor="m", min_size=c["title_min"])
    footer(ctx)
    top = bar + 22
    return [c["title_x"], top, W - 2 * c["title_x"], 492 - top]


def extras(ctx, s, box):
    x, y, w, h = box
    bottom = y + h
    if s.get("source"):
        label(ctx, x, 488, w, 14, s["source"], 11, "body")
        bottom = min(bottom, 482)
    if s.get("takeaway"):
        lines = count_lines(s["takeaway"], 20, w, True)
        th = 26 if lines == 1 else 48
        label(ctx, x, bottom - th, w, th, s["takeaway"], 20, "blue", bold=True, min_size=14, anchor="b")
        bottom -= th + 14
    if s.get("note"):
        n = s["note"]
        tag, text = (n.get("label", "Tip"), n["text"]) if isinstance(n, dict) else ("Tip", n)
        shape(ctx, x, bottom - 46, w, 46, fill="tip", radius=6)
        label(ctx, x + 14, bottom - 46, w - 28, 46, f"**{tag}:** {text}", 16, "strong", anchor="m", min_size=11)
        _recolor_first_run(ctx, "tip_ink")
        bottom -= 58
    if s.get("equation") and s.get("layout") != "equation":
        room = min((bottom - y) * 0.45, 90 + 70 * len(norm_equations(s["equation"])))
        eh = equation_panel(ctx, x, bottom - room, w, room, s["equation"], 28, dry=True)
        equation_panel(ctx, x, bottom - eh, w, eh, s["equation"], 28)
        bottom -= eh + 14
    if s.get("banner"):
        shape(ctx, x, bottom - 56, w, 56, fill="blue", radius=6)
        label(ctx, x + 20, bottom - 56, w - 40, 56, s["banner"], 20, "white", align="c", anchor="m", min_size=13)
        bottom -= 70
    return [x, y, w, bottom - y]


def _recolor_first_run(ctx, color):
    tb = ctx.slide.shapes[-1]
    r = tb.text_frame.paragraphs[0].runs
    if r:
        r[0].font.color.rgb = RGB(color)


def dark_slide(ctx):
    shape(ctx, 0, 0, W, H, fill="blue")


def lay_title(ctx, s):
    dark_slide(ctx)
    y = 110
    if s.get("kicker"):
        label(ctx, 40, y, 700, 20, s["kicker"].upper(), 15.8, "pale", bold=True)
    tsize = label(ctx, 40, 134, 860, 160, s.get("title", ""), 62, "white", bold=True, anchor="b", min_size=36, lh=1.12)
    y = 300
    if s.get("subtitle"):
        label(ctx, 40, y, 860, 32, s["subtitle"], 24, "blue_soft", min_size=14)
        y += 44
    meta = s.get("meta") or [ctx.deck.get("course", "")] + ctx.deck.get("institution", [])
    meta = [m for m in meta if m]
    if meta:
        my = max(y + 4, 340)
        label(ctx, 40, my, 860, min(500 - my, 34 * len(meta)), "\n".join(meta), 26, "white", min_size=12)
    return tsize


def lay_section(ctx, s):
    dark_slide(ctx)
    if s.get("number"):
        label(ctx, 50, 44, 200, 24, str(s["number"]), 18, "white", bold=True)
    label(ctx, 50, 150, 860, 96, s.get("title", ""), 40, "white", anchor="b", min_size=26)
    if s.get("subtitle"):
        label(ctx, 50, 256, 860, 60, s["subtitle"], 18, "white", min_size=12)
    footer(ctx, dark=True)


def lay_think(ctx, s):
    dark_slide(ctx)
    if s.get("kicker"):
        label(ctx, 64, 150, 800, 20, s["kicker"].upper(), 14.3, "pale", bold=True)
    label(ctx, 64, 180, 830, 96, s.get("question", s.get("title", "")), 36, "white", bold=True, min_size=22)
    y = 290
    if s.get("follow"):
        n = count_lines(s["follow"], 18, 800)
        fh = max(26, n * 22)
        shape(ctx, 64, y, 3, fh, fill="pale")
        label(ctx, 83, y + 2, 800, fh, s["follow"], 18, "blue_soft", min_size=12)
        y += fh + 20
    if s.get("pill", "Discuss in pairs · 2 min"):
        text = s.get("pill", "Discuss in pairs · 2 min")
        w = text_width(text, 14.3, True) + 32
        shape(ctx, 64, y, w, 32, fill="FBFBF8", radius=16)
        label(ctx, 64, y, w, 32, text, 14.3, "blue", bold=True, align="c", anchor="m")
    footer(ctx, dark=True)


def lay_bullets(ctx, s, box):
    x, y, w, h = box
    paras = parse_items(s.get("bullets"))
    tw = w
    if s.get("image"):
        tw = w * s.get("split", 0.55)
        place_image(ctx, s["image"], x + tw + 20, y, w - tw - 20, h)
        if s.get("image_caption"):
            label(ctx, x + tw + 20, y + h - 14, w - tw - 20, 14, s["image_caption"], 11, "body", align="c")
    write_paras(ctx, x, y, tw, h, paras, s.get("size", 28), 14)


def lay_figure(ctx, s, box):
    x, y, w, h = box
    cap_h = 0
    if s.get("caption"):
        cap_h = 30 if count_lines(s["caption"], 21, w) == 1 else 56
    place_image(ctx, s["image"], x, y, w, h - cap_h - (10 if cap_h else 0))
    if s.get("caption"):
        label(ctx, x, y + h - cap_h, w, cap_h, s["caption"], 21, "body", min_size=14, anchor="b")


def column_style(tone):
    return {
        "bad": ("alert_soft", "alert", "alert", "✗ "),
        "good": ("ok_soft", "ok", "ok", "✓ "),
        "plain": ("blue_soft", None, "blue", ""),
        "solid": ("blue", None, "white", ""),
    }[tone or "plain"]


def lay_columns(ctx, s, box):
    x, y, w, h = box
    cols = s["columns"]
    n = len(cols)
    gap = 22
    cw = (w - gap * (n - 1)) / n
    size = s.get("size", 22)
    for c in cols:
        paras = parse_items(c.get("bullets"))
        head = 26 + (24 if c.get("subtitle") else 0) + (16 if c.get("title") else 0)
        while size > 11 and paras_height(paras, size, cw - 34) > h - head - 34:
            size -= 0.5
    if not s.get("stretch", False) and not any(c.get("code") for c in cols):
        tallest = 0
        for c in cols:
            head = 14 + (38 if c.get("title") else 0) + (28 if c.get("subtitle") else 0)
            tallest = max(tallest, head + 4 + paras_height(parse_items(c.get("bullets")), size, cw - 34) + 26)
        y += max(0, (h - tallest) / 2 - 10)
        h = min(h, tallest)
    for i, c in enumerate(cols):
        cx = x + i * (cw + gap)
        fill, line, head_color, mark = column_style(c.get("tone"))
        shape(ctx, cx, y, cw, h, fill=fill, line=line, radius=4)
        ty = y + 14
        ink = "white" if c.get("tone") == "solid" else "ink"
        if c.get("title"):
            label(ctx, cx + 17, ty, cw - 34, 32, mark + c["title"], 24, head_color, bold=True, min_size=15)
            ty += 38
        if c.get("subtitle"):
            label(ctx, cx + 17, ty, cw - 34, 20, c["subtitle"], 14, "muted" if ink == "ink" else "pale", bold=True, min_size=10)
            ty += 28
        paras = parse_items(c.get("bullets"))
        if paras:
            write_paras(ctx, cx + 17, ty + 4, cw - 34, y + h - ty - 18, paras, size, max(10, size - 1), color=ink, bullet="•", bullet_color=ink)
        if c.get("code"):
            code_block(ctx, cx + 17, ty + 4, cw - 34, y + h - ty - 18, c["code"], c.get("lang"), "light")


def lay_table(ctx, s, box):
    x, y, w, h = box
    cols = s["columns"]
    rows = s["rows"]
    nc = len(cols)
    if s.get("widths"):
        tot = sum(s["widths"])
        widths = [w * v / tot for v in s["widths"]]
    else:
        lens = [max([len(str(cols[i]))] + [len(str(r[i])) for r in rows]) for i in range(nc)]
        lens = [min(max(v, 6), 60) for v in lens]
        widths = [w * v / sum(lens) for v in lens]
    size = s.get("size", 24)

    def total(sz):
        t = 0
        for r in [cols] + rows:
            t += max(count_lines(str(r[i]), sz, widths[i] - 14, r is cols) for i in range(nc)) * sz * 1.2 + 10
        return t

    while size > 9 and total(size) > h:
        size -= 0.5
    if total(size) > h:
        ctx.warn("table overflow")
    th = min(h, total(size))
    y += max(0, (h - th) / 2 - 10)
    gs = ctx.slide.shapes.add_table(len(rows) + 1, nc, E(x), E(y), E(w), E(th))
    tbl = gs.table
    for i, cw in enumerate(widths):
        tbl.columns[i].width = E(cw)
    for ri, r in enumerate([cols] + rows):
        rh = max(count_lines(str(r[i]), size, widths[i] - 14, ri == 0) for i in range(nc)) * size * 1.2 + 10
        tbl.rows[ri].height = E(rh)
        for ci in range(nc):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGB("blue" if ri == 0 else ("row_a" if ri % 2 else "row_b"))
            cell.margin_left = cell.margin_right = E(7)
            cell.margin_top = cell.margin_bottom = E(4)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.line_spacing = 1.0
            add_runs(p, str(r[ci]), size, "white" if ri == 0 else "strong", ri == 0 or (ci == 0 and s.get("bold_first", True)), code_color="blue")


LIGHT_TOKENS = [
    ("Comment", "6E7781"),
    ("Keyword", "CF222E"),
    ("Name.Function", "8250DF"),
    ("Name.Class", "8250DF"),
    ("Name.Builtin", "0550AE"),
    ("Name.Tag", "116329"),
    ("Name.Attribute", "0550AE"),
    ("Literal.String", "0A3069"),
    ("Literal.Number", "0550AE"),
    ("Operator.Word", "CF222E"),
]
DARK_TOKENS = [
    ("Comment", "8B949E"),
    ("Keyword", "FF7B72"),
    ("Name.Function", "D2A8FF"),
    ("Name.Class", "D2A8FF"),
    ("Name.Builtin", "79C0FF"),
    ("Name.Tag", "7EE787"),
    ("Name.Attribute", "79C0FF"),
    ("Literal.String", "A5D6FF"),
    ("Literal.Number", "79C0FF"),
    ("Operator.Word", "FF7B72"),
]


def highlight(code, lang, theme):
    base = "code_ink" if theme == "light" else "dark_ink"
    table = LIGHT_TOKENS if theme == "light" else DARK_TOKENS
    lines = [[]]
    try:
        from pygments import lex
        from pygments.lexers import TextLexer, get_lexer_by_name

        lexer = get_lexer_by_name(lang) if lang else TextLexer()
        toks = list(lex(code, lexer))
    except Exception:
        toks = [(None, code)]
    for ttype, val in toks:
        color = base
        name = str(ttype).replace("Token.", "") if ttype is not None else ""
        for prefix, c in table:
            if name.startswith(prefix):
                color = c
                break
        if name.startswith("Comment"):
            if "✗" in val:
                color = "CF222E" if theme == "light" else "FF7B72"
            elif "✓" in val:
                color = "1A7F37" if theme == "light" else "7EE787"
        parts = val.split("\n")
        for i, part in enumerate(parts):
            if i:
                lines.append([])
            if part:
                lines[-1].append((part, color))
    while lines and not lines[-1]:
        lines.pop()
    return lines


def code_block(ctx, x, y, w, h, code, lang=None, theme="light", title=None, max_size=14):
    if title:
        label(ctx, x, y, w, 22, title, 16, "blue", bold=True)
        y += 26
        h -= 26
    code = code.rstrip("\n")
    raw = code.split("\n")
    pad = 12
    size = max_size
    longest = max(raw, key=lambda l: text_width(l, 10, mono=True)) if raw else ""
    while size > 7 and (text_width(longest, size, mono=True) * 1.07 > w - 2 * pad or len(raw) * size * 1.25 > h - 2 * pad):
        size -= 0.5
    if text_width(longest, size, mono=True) * 1.07 > w - 2 * pad or len(raw) * size * 1.25 > h - 2 * pad:
        ctx.warn("code block too large; split it")
    bh = min(h, len(raw) * size * 1.25 + 2 * pad + 4)
    if theme == "light":
        shape(ctx, x, y, w, bh, fill="code_bg", line="code_line", radius=4)
    else:
        shape(ctx, x, y, w, bh, fill="dark_bg", radius=4)
    _, tf = textbox(ctx.slide, x + pad, y + pad, w - 2 * pad, bh - 2 * pad)
    for i, line in enumerate(highlight(code, lang, theme)):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.0
        if not line:
            line = [(" ", "code_ink")]
        for text, color in line:
            r = p.add_run()
            r.text = text
            r.font.size = Pt(size)
            r.font.name = MONO
            r.font.color.rgb = RGB(color)
    return y + bh


def points(ctx, x, y, w, h, items, numbered=True):
    n = len(items)
    tw = w - (50 if numbered else 0)
    tsize, dsize = 26, 21

    def need(ts, ds):
        worst = 0
        for it in items:
            hh = count_lines(it.get("title", ""), ts, tw, True) * ts * 1.2
            if it.get("text"):
                hh += ts * 0.15 + count_lines(it["text"], ds, tw) * ds * 1.2
            worst = max(worst, hh)
        return worst + 14

    while (tsize > 12 or dsize > 9) and need(tsize, dsize) * n > h:
        tsize = max(12, tsize - 0.5)
        dsize = max(9, dsize - 0.5)
    if need(tsize, dsize) * n > h:
        ctx.warn("points overflow")
    row = min(h / max(1, n), need(tsize, dsize) + 22)
    y += max(0, (h - row * n) / 2 - 10)
    for i, it in enumerate(items):
        ry = y + i * row
        if numbered:
            shape(ctx, x, ry + 4, 32, 32, fill="blue", kind=MSO_SHAPE.OVAL)
            label(ctx, x, ry + 4, 32, 32, str(it.get("num", i + 1)), 15, "white", bold=True, align="c", anchor="m")
        tx = x + (50 if numbered else 0)
        th = count_lines(it.get("title", ""), tsize, tw, True) * tsize * 1.2
        label(ctx, tx, ry, tw, th + 2, it.get("title", ""), tsize, "strong", bold=True, min_size=tsize)
        if it.get("text"):
            label(ctx, tx, ry + th + tsize * 0.15, tw, row - th - 4, it["text"], dsize, "body", min_size=dsize)


def lay_code(ctx, s, box):
    x, y, w, h = box
    blocks = s.get("blocks") or [{"code": s["code"], "lang": s.get("lang"), "title": s.get("code_title")}]
    side = s.get("points") or s.get("bullets")
    cw = w * s.get("split", 0.56) if side else w
    gap = 14
    each = (h - gap * (len(blocks) - 1)) / len(blocks)
    cy = y
    for b in blocks:
        end = code_block(ctx, x, cy, cw, each, b["code"], b.get("lang"), b.get("theme", s.get("theme", "light")), b.get("title"))
        cy = end + gap
    if s.get("points"):
        points(ctx, x + cw + 26, y, w - cw - 26, h, s["points"])
    elif s.get("bullets"):
        write_paras(ctx, x + cw + 26, y, w - cw - 26, h, parse_items(s["bullets"]), 20, 12)


def lay_points(ctx, s, box):
    x, y, w, h = box
    tw = w
    if s.get("image"):
        tw = w * 0.5
        place_image(ctx, s["image"], x + tw + 24, y, w - tw - 24, h)
    points(ctx, x, y, tw, h, s["items"], s.get("numbered", True))


def lay_steps(ctx, s, box):
    x, y, w, h = box
    items = s["items"]
    n = len(items)
    gap = 29
    cw = (w - gap * (n - 1)) / n
    has_below = bool(s.get("code"))
    room = h * 0.5 if has_below else h
    hi = s.get("highlight", n - 1 if s.get("highlight_last", True) else -1)
    tsize, bsize = s.get("title_size", 20), s.get("size", 19)

    def need(ts, bs):
        return 66 + max(count_lines(it.get("text", ""), bs, cw - 34) * bs * 1.2 for it in items) + 14

    while tsize > 12 and any(text_width(it.get("title", ""), tsize, True) > cw - 72 for it in items):
        tsize -= 0.5
    while bsize > 9 and need(tsize, bsize) > room:
        bsize -= 0.5
    if need(tsize, bsize) > room:
        ctx.warn("steps overflow")
    ch = s.get("height") or min(room, max(150, need(tsize, bsize)))
    if not has_below:
        y += max(0, (h - ch) / 2 - 10)
    for i, it in enumerate(items):
        cx = x + i * (cw + gap)
        solid = i == hi
        shape(ctx, cx, y, cw, ch, fill="blue" if solid else "blue_card", radius=8)
        shape(ctx, cx + 13, y + 13, 36, 36, fill="white" if solid else "blue", kind=MSO_SHAPE.OVAL)
        label(ctx, cx + 13, y + 13, 36, 36, str(i + 1), 16, "blue" if solid else "white", bold=True, align="c", anchor="m")
        label(ctx, cx + 60, y + 13, cw - 70, 36, it.get("title", ""), tsize, "white" if solid else "blue", bold=True, anchor="m", min_size=11)
        label(ctx, cx + 17, y + 62, cw - 34, ch - 70, it.get("text", ""), bsize, "white" if solid else "strong", min_size=bsize)
        if i < n - 1:
            label(ctx, cx + cw, y + ch / 2 - 18, gap, 36, "›", 30, "blue", bold=True, align="c", anchor="m")
    if has_below:
        code_block(ctx, x, y + ch + 22, w, h - ch - 22, s["code"], s.get("lang"), s.get("theme", "light"))


def lay_cards(ctx, s, box):
    x, y, w, h = box
    items = s["items"]
    n = len(items)
    cols = s.get("cols") or (n if n <= 3 else 2 if n == 4 else 3 if n <= 6 else 4)
    nrows = (n + cols - 1) // cols
    gx, gy = 22, 18
    cw = (w - gx * (cols - 1)) / cols
    ch = (h - gy * (nrows - 1)) / nrows
    hi = set(s.get("highlight", []))
    numbered = s.get("numbered", False)
    iw = cw - 34
    head = 30 if numbered else 14

    def need(ts, bs):
        worst = 0
        for it in items:
            hh = count_lines(it.get("title", ""), ts, iw, True) * ts * 1.2
            if it.get("text"):
                hh += 8 + count_lines(it["text"], bs, iw) * bs * 1.2
            worst = max(worst, hh)
        return worst + head + 18

    tsize, bsize = s.get("title_size", 26), s.get("size", 21)
    while (tsize > 12 or bsize > 9) and need(tsize, bsize) > ch:
        tsize = max(12, tsize - 0.5)
        bsize = max(9, bsize - 0.5)
    if need(tsize, bsize) > ch:
        ctx.warn("cards overflow")
    if not s.get("stretch", False):
        ch = min(ch, need(tsize, bsize) + 10)
        y += max(0, (h - (nrows * ch + gy * (nrows - 1))) / 2 - 10)
    for i, it in enumerate(items):
        cx = x + (i % cols) * (cw + gx)
        cy = y + (i // cols) * (ch + gy)
        solid = i in hi
        shape(ctx, cx, cy, cw, ch, fill="blue" if solid else "blue_card", radius=6)
        tx = cx + 17
        if numbered:
            label(ctx, tx, cy + 10, 40, 18, f"{i + 1:02d}", 13, "pale" if solid else "blue", bold=True)
        ty = cy + head
        th = count_lines(it.get("title", ""), tsize, iw, True) * tsize * 1.2
        label(ctx, tx, ty, iw, th + 2, it.get("title", ""), tsize, "white" if solid else "blue", bold=True, min_size=tsize)
        if it.get("text"):
            label(ctx, tx, ty + th + 8, iw, cy + ch - ty - th - 12, it["text"], bsize, "white" if solid else "strong", min_size=bsize)


NODE = {
    "light": ("E8EEF6", "node_line", "node_ink", False),
    "solid": ("blue", "blue", "white", False),
    "alert": ("white", "alert", "alert", False),
    "ok": ("ok_soft", "ok", "ok", False),
    "ghost": ("white", "blue", "ink", True),
    "muted": ("code_bg", "code_line", "body", False),
}


def lay_flow(ctx, s, box):
    x, y, w, h = box
    nodes = s["nodes"]
    order = [n["id"] for n in nodes]
    by = {n["id"]: n for n in nodes}
    edges = s.get("edges")
    if edges is None:
        edges = [{"from": a, "to": b} for a, b in zip(order, order[1:])]
    layer = {i: by[i].get("layer", 0) for i in order}
    for _ in range(len(order)):
        changed = False
        for e in edges:
            if e.get("back") or "layer" in by[e["to"]]:
                continue
            if layer[e["to"]] < layer[e["from"]] + 1:
                layer[e["to"]] = layer[e["from"]] + 1
                changed = True
        if not changed:
            break
    L = max(layer.values()) + 1
    cols = [[i for i in order if layer[i] == k] for k in range(L)]
    tb = s.get("direction", "LR") == "TB"
    gap = s.get("gap", 70 if any(e.get("label") for e in edges) else 46)
    pos = {}
    if not tb:
        nw = min(s.get("node_w", 215), (w - gap * (L - 1)) / L)
        total = nw * L + gap * (L - 1)
        ox = x + (w - total) / 2
        for k, col in enumerate(cols):
            m = len(col)
            nh = min(s.get("node_h", 110 if m == 1 else 70), (h - 18 * (m - 1)) / m)
            vg = min(40, (h - nh * m) / max(1, m - 1)) if m > 1 else 0
            colh = nh * m + vg * (m - 1)
            oy = y + (h - colh) / 2
            for j, nid in enumerate(col):
                pos[nid] = (ox + k * (nw + gap), oy + j * (nh + vg), nw, nh)
    else:
        nh = min(s.get("node_h", 56), (h - gap * (L - 1)) / L)
        total = nh * L + gap * (L - 1)
        oy = y + (h - total) / 2
        for k, col in enumerate(cols):
            m = len(col)
            nw = min(s.get("node_w", 190), (w - 24 * (m - 1)) / m)
            hg = min(60, (w - nw * m) / max(1, m - 1)) if m > 1 else 0
            roww = nw * m + hg * (m - 1)
            ox = x + (w - roww) / 2
            for j, nid in enumerate(col):
                pos[nid] = (ox + j * (nw + hg), oy + k * (nh + gap), nw, nh)
    for g in s.get("groups", []):
        rs = [pos[i] for i in g["nodes"] if i in pos]
        if not rs:
            continue
        gx0 = min(r[0] for r in rs) - 14
        gy0 = min(r[1] for r in rs) - 30
        gx1 = max(r[0] + r[2] for r in rs) + 14
        gy1 = max(r[1] + r[3] for r in rs) + 14
        shape(ctx, gx0, gy0, gx1 - gx0, gy1 - gy0, fill="blue_soft", line="blue", lw=1)
        label(ctx, gx0 + 10, gy0 + 6, gx1 - gx0 - 20, 16, g.get("label", "").upper(), 11, "blue", bold=True, min_size=8)
    for e in edges:
        a, b = pos[e["from"]], pos[e["to"]]
        la, lb = layer[e["from"]], layer[e["to"]]
        if not tb:
            if lb > la:
                p1, p2 = (a[0] + a[2], a[1] + a[3] / 2), (b[0], b[1] + b[3] / 2)
            elif lb < la:
                p1, p2 = (a[0], a[1] + a[3] / 2), (b[0] + b[2], b[1] + b[3] / 2)
            else:
                down = b[1] > a[1]
                p1 = (a[0] + a[2] / 2, a[1] + (a[3] if down else 0))
                p2 = (b[0] + b[2] / 2, b[1] + (0 if down else b[3]))
        else:
            if lb > la:
                p1, p2 = (a[0] + a[2] / 2, a[1] + a[3]), (b[0] + b[2] / 2, b[1])
            elif lb < la:
                p1, p2 = (a[0] + a[2] / 2, a[1]), (b[0] + b[2] / 2, b[1] + b[3])
            else:
                right = b[0] > a[0]
                p1 = (a[0] + (a[2] if right else 0), a[1] + a[3] / 2)
                p2 = (b[0] + (0 if right else b[2]), b[1] + b[3] / 2)
        arrow(ctx, p1[0], p1[1], p2[0], p2[1], color=e.get("color", "blue"), dash=e.get("dashed", False))
        if e.get("label"):
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            if not tb and abs(p1[1] - p2[1]) < 2:
                my -= 14
            pill(ctx, mx, my, e["label"])
    for nid in order:
        n = by[nid]
        bx, byy, bw, bh = pos[nid]
        fill, line, ink, dash = NODE[n.get("kind", "light")]
        shape(ctx, bx, byy, bw, bh, fill=fill, line=line, lw=1.1, dash=dash)
        boxed_text(ctx, bx, byy, bw, bh, n.get("label", nid), s.get("size", 17), ink, bold=True, sub=n.get("sub"), min_size=9, sub_bold=True)
    if s.get("caption"):
        label(ctx, x, y + h - 20, w, 20, s["caption"], 12, "muted", align="c")


def lay_mapping(ctx, s, box):
    x, y, w, h = box
    rows = s["rows"]
    heads = s.get("headers", {})
    top = y
    lw_, gap, mw = w * 0.36, 52, w * 0.2
    if heads:
        label(ctx, x, y, lw_, 16, heads.get("from", "").upper(), 12, "alert", bold=True)
        label(ctx, x + lw_ + gap, y, mw, 16, heads.get("to", "").upper(), 12, "blue", bold=True)
        top += 26
    n = len(rows)
    rg = 12
    rh = min(58, (y + h - top - rg * (n - 1)) / n)
    for i, r in enumerate(rows):
        ry = top + i * (rh + rg)
        shape(ctx, x, ry, lw_, rh, fill="white", line="alert")
        boxed_text(ctx, x, ry, lw_, rh, r["from"], 15, "alert", bold=True, min_size=10)
        arrow(ctx, x + lw_ + 8, ry + rh / 2, x + lw_ + gap - 8, ry + rh / 2)
        shape(ctx, x + lw_ + gap, ry, mw, rh, fill="blue", line="blue")
        boxed_text(ctx, x + lw_ + gap, ry, mw, rh, r["to"], 15, "white", bold=True, min_size=10)
        if r.get("text"):
            tx = x + lw_ + gap + mw + 16
            label(ctx, tx, ry, x + w - tx, rh, r["text"], 15, "ink", anchor="m", min_size=10)


def lay_statement(ctx, s, box):
    x, y, w, h = box
    qh = h * (0.4 if s.get("items") else 0.8)
    label(ctx, x + 40, y, w - 80, qh - 24, s["quote"], 30, "blue", bold=True, align="c", anchor="m", min_size=18)
    if s.get("by"):
        label(ctx, x, y + qh - 22, w, 18, "— " + s["by"], 13, "muted", align="c")
    if s.get("items"):
        lay_cards(ctx, {"items": s["items"], "highlight": s.get("highlight", [])}, [x, y + qh + 10, w, h - qh - 10])


def lay_lab(ctx, s, box):
    x, y, w, h = box
    lw_ = w * 0.6
    steps = s["steps"]
    cy = y
    per = h / max(1, len(steps))
    for i, st in enumerate(steps):
        label(ctx, x, cy, lw_, 20, f"**{i + 1}** {st['title']}", 15.8, "strong", bold=True)
        _recolor_first_run(ctx, "blue")
        cy = code_block(ctx, x, cy + 24, lw_, per - 34, st["code"], st.get("lang", "bash"), "dark", max_size=12) + 12
    pr = s.get("predict")
    if pr:
        px = x + lw_ + 28
        pw = w - lw_ - 28
        ph = min(h - 30, 210)
        shape(ctx, px, y, pw, ph, fill="blue_soft")
        shape(ctx, px, y, pw, 4, fill="blue")
        label(ctx, px + 20, y + 22, pw - 40, 28, pr.get("title", "Predict"), 21.8, "blue", bold=True)
        label(ctx, px + 20, y + 58, pw - 40, 50, pr["text"], 15.8, "strong", min_size=11)
        shape(ctx, px + 20, y + 116, pw - 40, ph - 136, line="blue", dash=True)
        label(ctx, px + 32, y + 126, pw - 60, 16, pr.get("hint", "Your prediction:"), 12, "4A5568")
        if s.get("link"):
            label(ctx, px, y + ph + 12, pw, 16, s["link"], 12, "4A5568")


def lay_image(ctx, s, box):
    lay_figure(ctx, s, box)


def norm_equations(eqs):
    if isinstance(eqs, (str, dict)):
        eqs = [eqs]
    return [e if isinstance(e, dict) else {"tex": e} for e in eqs]


def equation_panel(ctx, x, y, w, h, eqs, max_size=30, panel=True, color="strong", dry=False):
    eqs = norm_equations(eqs)
    rendered = []
    for e in eqs:
        png, ew, eh, note = texmath.display(e["tex"], T.get(color, color))
        if note and not dry:
            ctx.warn(f"equation: {note}: {e['tex'][:50]}")
        rendered.append((png, ew, eh, e.get("label")))
    pad, gap = (18, 14) if panel else (0, 12)
    lab = 20
    n = len(rendered)
    slot = (h - 2 * pad - gap * (n - 1)) / max(1, n)
    size = max_size
    for png, ew, eh, lb in rendered:
        if png:
            size = min(size, (w - 2 * pad) / ew * 10, (slot - (lab if lb else 0)) / eh * 10)
    used = sum((eh * size / 10 if png else 20) + (lab if lb else 0) for png, ew, eh, lb in rendered) + gap * (n - 1) + 2 * pad
    if dry:
        return used
    if size < 16:
        ctx.warn(f"equation shrunk to {size:.0f}pt (body text is 20 to 24); give it more room or split it")
    oy = y + max(0, (h - used) / 2)
    if panel:
        shape(ctx, x, oy, w, used, fill="blue_card", radius=6)
    cy = oy + pad
    for png, ew, eh, lb in rendered:
        if png:
            dw, dh = ew * size / 10, eh * size / 10
            ctx.slide.shapes.add_picture(str(png), E(x + (w - dw) / 2), E(cy), E(dw), E(dh))
            cy += dh
        else:
            label(ctx, x, cy, w, 20, "equation failed to render", 12, "alert", align="c")
            cy += 20
        if lb:
            label(ctx, x + pad, cy + 3, w - 2 * pad, lab - 3, lb, 13, "muted", align="c", min_size=9)
            cy += lab
        cy += gap
    return used


def lay_equation(ctx, s, box):
    x, y, w, h = box
    eqs = s.get("equations") or s.get("equation") or s.get("tex")
    side = s.get("bullets") or s.get("points")
    pos = s.get("side", "below")
    if not side:
        equation_panel(ctx, x, y, w, h, eqs, s.get("size", 40))
        return
    if pos == "right":
        ew = w * s.get("split", 0.55)
        equation_panel(ctx, x, y, ew, h, eqs, s.get("size", 32))
        tx, tw = x + ew + 26, w - ew - 26
        if s.get("points"):
            points(ctx, tx, y, tw, h, s["points"])
        else:
            write_paras(ctx, tx, y, tw, h, parse_items(s["bullets"]), 24, 12, anchor="m")
        return
    n = len(norm_equations(eqs))
    size = s.get("size", 34)
    room = min(h * 0.58, 110 + 85 * n)
    used = equation_panel(ctx, x, y, w, room, eqs, size, dry=True)
    gap = 24
    if s.get("points"):
        equation_panel(ctx, x, y, w, used, eqs, size)
        points(ctx, x, y + used + gap, w, h - used - gap, s["points"])
        return
    paras = parse_items(s["bullets"])
    th = min(paras_height(paras, 24, w), h - used - gap)
    y0 = y + max(0, (h - used - gap - th) / 2)
    equation_panel(ctx, x, y0, w, used, eqs, size)
    write_paras(ctx, x, y0 + used + gap, w, y + h - (y0 + used + gap), paras, 24, 12)


CONTENT = {
    "bullets": lay_bullets,
    "summary": lay_bullets,
    "figure": lay_figure,
    "image": lay_image,
    "columns": lay_columns,
    "compare": lay_columns,
    "table": lay_table,
    "code": lay_code,
    "points": lay_points,
    "steps": lay_steps,
    "cards": lay_cards,
    "agenda": lambda c, s, b: lay_cards(c, {**s, "numbered": True}, b),
    "flow": lay_flow,
    "mapping": lay_mapping,
    "statement": lay_statement,
    "lab": lay_lab,
    "equation": lay_equation,
    "blank": lambda c, s, b: None,
}
FULL = {"title": lay_title, "section": lay_section, "think": lay_think}


def build(spec_path, out_path):
    spec_path = pathlib.Path(spec_path)
    text = spec_path.read_text()
    if spec_path.suffix in (".yaml", ".yml"):
        import yaml

        spec = yaml.safe_load(text)
    else:
        spec = json.loads(text)
    deck = spec.get("deck", {})
    prs = Presentation()
    prs.slide_width = E(W)
    prs.slide_height = E(H)
    ctx = Ctx(prs, deck, spec_path.parent)
    blank = prs.slide_layouts[6]
    for i, s in enumerate(spec["slides"], start=1):
        ctx.index = i
        ctx.spec = s
        ctx.slide = prs.slides.add_slide(blank)
        layout = s.get("layout", "bullets")
        if layout in FULL:
            FULL[layout](ctx, s)
        elif layout in CONTENT:
            box = chrome(ctx, s)
            box = extras(ctx, s, box)
            CONTENT[layout](ctx, s, box)
        else:
            ctx.warn(f"unknown layout {layout}")
        if s.get("notes"):
            ctx.slide.notes_slide.notes_text_frame.text = s["notes"]
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    report = out_path.with_suffix(".lint.json")
    report.write_text(json.dumps(WARNINGS, indent=2, ensure_ascii=False))
    missing = [k for k, v in FONT_FILES.items() if not v]
    print(f"built {out_path} ({len(spec['slides'])} slides)")
    if missing:
        print(f"WARNING: font files not found for {missing}; text fitting is approximate. Install Roboto Condensed and Roboto Mono.")
    if WARNINGS:
        print(f"{len(WARNINGS)} layout warnings -> {report}")
        for w_ in WARNINGS:
            print(f"  slide {w_['slide']} [{w_['title'][:40]}]: {w_['issue']}")
    else:
        print("no layout warnings")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: build_deck.py <spec.yaml|spec.json> <out.pptx>")
        sys.exit(2)
    build(sys.argv[1], sys.argv[2])
