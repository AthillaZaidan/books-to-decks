import glob
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tempfile

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε", "zeta": "ζ",
    "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν",
    "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "ϕ", "varphi": "φ",
    "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
    "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}
SYMBOLS = {
    "times": "×", "cdot": "·", "cdots": "⋯", "ldots": "…", "dots": "…", "le": "≤", "leq": "≤", "ge": "≥",
    "geq": "≥", "neq": "≠", "ne": "≠", "approx": "≈", "sim": "∼", "simeq": "≃", "equiv": "≡", "propto": "∝",
    "infty": "∞", "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆", "supset": "⊃", "cup": "∪",
    "cap": "∩", "forall": "∀", "exists": "∃", "partial": "∂", "nabla": "∇", "sum": "Σ", "prod": "Π",
    "int": "∫", "to": "→", "rightarrow": "→", "leftarrow": "←", "Rightarrow": "⇒", "Leftarrow": "⇐",
    "leftrightarrow": "↔", "Leftrightarrow": "⇔", "mapsto": "↦", "gets": "←", "pm": "±", "mp": "∓",
    "circ": "∘", "star": "⋆", "ast": "∗", "top": "⊤", "bot": "⊥", "mid": "|", "langle": "⟨",
    "rangle": "⟩", "lceil": "⌈", "rceil": "⌉", "lfloor": "⌊", "rfloor": "⌋", "emptyset": "∅",
    "varnothing": "∅", "neg": "¬", "land": "∧", "lor": "∨", "oplus": "⊕", "otimes": "⊗", "odot": "⊙",
    "ell": "ℓ", "hbar": "ℏ", "prime": "′", "lvert": "|", "rvert": "|", "vert": "|", "Vert": "‖",
    "lVert": "‖", "rVert": "‖", "backslash": "\\", "degree": "°", "uparrow": "↑", "downarrow": "↓",
    "R": "ℝ", "N": "ℕ", "Z": "ℤ",
}
NAMED = {"log", "ln", "exp", "max", "min", "arg", "argmax", "argmin", "sin", "cos", "tan", "det", "lim", "sup", "inf", "Pr", "softmax", "ReLU", "sgn"}
SPACES = {",": " ", ";": " ", ":": " ", "!": "", "quad": "  ", "qquad": "   ", " ": " "}
DROP = {"left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "displaystyle", "textstyle", "limits", "nolimits"}
WRAPPERS = {"mathbf", "mathrm", "mathit", "mathsf", "mathtt", "text", "textbf", "textit", "operatorname", "boldsymbol", "bm", "mathbb", "mathcal", "mathfrak"}
ACCENTS = {"hat": "\u0302", "widehat": "\u0302", "bar": "\u0304", "overline": "\u0305", "tilde": "\u0303", "widetilde": "\u0303", "vec": "\u20d7", "dot": "\u0307", "ddot": "\u0308"}
BLACKBOARD = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ", "E": "𝔼", "P": "ℙ"}


def _arg(s, i):
    while i < len(s) and s[i] == " ":
        i += 1
    if i >= len(s):
        return "", i
    if s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
                depth += 1
            elif s[j] == "}" and s[j - 1] != "\\":
                depth -= 1
                if depth == 0:
                    return s[i + 1 : j], j + 1
            j += 1
        return s[i + 1 :], len(s)
    if s[i] == "\\":
        m = re.match(r"\\([A-Za-z]+|.)", s[i:])
        return m.group(0), i + len(m.group(0))
    return s[i], i + 1


BOLD_WRAPPERS = {"mathbf", "boldsymbol", "bm", "textbf"}
ATOM = re.compile(r"[\w.′√]+")


def _flat(s):
    return "".join(t for t, _, _ in _walk(s, "m"))


def _wrap(segs):
    main = "".join(t for t, k, _ in segs if k == "m")
    if len(main) <= 1 or ATOM.fullmatch(main):
        return segs
    return [("(", "m", False)] + segs + [(")", "m", False)]


def _walk(s, kind, bold=False):
    segs = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name in ("frac", "dfrac", "tfrac"):
                a, i = _arg(s, i)
                b, i = _arg(s, i)
                segs += _wrap(_walk(a, kind, bold)) + [("/", kind, False)] + _wrap(_walk(b, kind, bold))
            elif name == "sqrt":
                a, i = _arg(s, i)
                segs += [("√", kind, False)] + _wrap(_walk(a, kind, bold))
            elif name in ACCENTS:
                a, i = _arg(s, i)
                segs.append((_flat(a) + ACCENTS[name], kind, bold))
            elif name == "mathbb":
                a, i = _arg(s, i)
                segs.append(("".join(BLACKBOARD.get(ch, ch) for ch in _flat(a)), kind, False))
            elif name in WRAPPERS:
                a, i = _arg(s, i)
                segs += _walk(a, kind, bold or name in BOLD_WRAPPERS)
            elif name in GREEK:
                segs.append((GREEK[name], kind, bold))
            elif name in SYMBOLS:
                segs.append((SYMBOLS[name], kind, False))
            elif name in NAMED:
                segs.append((name, kind, bold))
            elif name in SPACES:
                segs.append((SPACES[name], kind, False))
            elif name in DROP:
                pass
            else:
                segs.append((name, kind, bold))
        elif c in "^_":
            a, i = _arg(s, i + 1)
            sub = "sup" if c == "^" else "sub"
            segs += [(t, sub, bd) for t, _, bd in _walk(a, sub, bold)]
        elif c in "{}":
            i += 1
        elif c == "~":
            segs.append((" ", kind, False))
            i += 1
        elif c == "'":
            segs.append(("′", kind, False))
            i += 1
        elif c == "-":
            segs.append(("−", kind, False))
            i += 1
        else:
            segs.append((c, kind, bold and not c.isspace()))
            i += 1
    return segs


OPENERS = "([{⌈⌊⟨"
CLOSERS = ")]}⌉⌋⟩"
RELATIONS = "=≠<>≤≥≈≡∼∝∈∉⊂⊆⊃⊇←→⇐⇒⇔↦"


def _tidy(t):
    t = re.sub(r"\s+", " ", t)
    t = re.sub(rf"([{re.escape(OPENERS)}]) ", r"\1", t)
    t = re.sub(rf" ([{re.escape(CLOSERS)}])", r"\1", t)
    return re.sub(rf" ([{RELATIONS}])", " \\1", t)


def inline(tex):
    out = []
    for t, k, bd in _walk(tex.strip(), "m"):
        if not t:
            continue
        style = k + ("!" if bd else "")
        if out and out[-1][1] == style:
            out[-1] = (out[-1][0] + t, style)
        else:
            out.append((t, style))
    return [(_tidy(t), st) for t, st in out]


def latex_binary():
    found = shutil.which("pdflatex")
    if found:
        return found
    for pattern in ("~/Library/TinyTeX/bin/*/pdflatex", "/Library/TeX/texbin/pdflatex", "/usr/local/texlive/*/bin/*/pdflatex", "~/.TinyTeX/bin/*/pdflatex"):
        hits = glob.glob(str(pathlib.Path(pattern).expanduser()))
        if hits:
            return hits[0]
    return None


CACHE = pathlib.Path(tempfile.gettempdir()) / "book_to_decks_tex"
DOC = "\\documentclass[10pt]{article}\n\\usepackage{amsmath,amssymb,bm}\n\\usepackage{xcolor}\n\\pagestyle{empty}\n\\begin{document}\n\\noindent\\color[HTML]{%s}$\\displaystyle %s$\n\\end{document}\n"


def _render_latex(tex, color, png):
    exe = latex_binary()
    if not exe:
        return None, "pdflatex not found"
    import pymupdf

    work = pathlib.Path(tempfile.mkdtemp(prefix="eq_"))
    (work / "eq.tex").write_text(DOC % (color, tex))
    proc = subprocess.run([exe, "-interaction=nonstopmode", "-halt-on-error", "eq.tex"], cwd=work, capture_output=True, text=True, timeout=120)
    pdf = work / "eq.pdf"
    if proc.returncode != 0 or not pdf.exists():
        err = next((l for l in proc.stdout.splitlines() if l.startswith("!")), "LaTeX error")
        shutil.rmtree(work, ignore_errors=True)
        return None, err
    page = pymupdf.open(pdf)[0]
    box = None
    for _, r in page.get_bboxlog():
        r = pymupdf.Rect(r)
        if r.is_empty or r.width > page.rect.width * 0.95:
            continue
        box = r if box is None else box | r
    if box is None:
        shutil.rmtree(work, ignore_errors=True)
        return None, "empty LaTeX output"
    box = pymupdf.Rect(box.x0 - 1, box.y0 - 1, box.x1 + 1, box.y1 + 1)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(16, 16), clip=box, alpha=True)
    pix.save(png)
    shutil.rmtree(work, ignore_errors=True)
    return (box.width, box.height), None


def _render_mathtext(tex, color, png):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    clean = re.sub(r"\\(displaystyle|left|right|bm|boldsymbol)\b", "", tex)
    fig = plt.figure(figsize=(0.01, 0.01))
    fig.text(0, 0, f"${clean}$", fontsize=10, color="#" + color)
    try:
        fig.savefig(png, dpi=1152, transparent=True, bbox_inches="tight", pad_inches=0.02)
    except Exception as exc:
        plt.close(fig)
        return None, f"mathtext error: {exc}"
    plt.close(fig)
    from PIL import Image

    with Image.open(png) as im:
        w, h = im.size
    return (w / 16, h / 16), None


def display(tex, color="262626"):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{tex}|{color}".encode()).hexdigest()[:20]
    png = CACHE / f"{key}.png"
    meta = CACHE / f"{key}.json"
    if png.exists() and meta.exists():
        d = json.loads(meta.read_text())
        return png, d["w"], d["h"], d.get("note")
    size, err = _render_latex(tex, color, png)
    if size is not None:
        meta.write_text(json.dumps({"w": size[0], "h": size[1]}))
        return png, size[0], size[1], None
    note = f"LaTeX failed ({err}); used matplotlib mathtext"
    fallback = CACHE / f"{key}-mathtext.png"
    size, err2 = _render_mathtext(tex, color, fallback)
    if size is None:
        return None, 0, 0, f"{note}; {err2}"
    return fallback, size[0], size[1], note


if __name__ == "__main__":
    import sys
    png, w, h, note = display(sys.argv[1] if len(sys.argv) > 1 else r"e^{i\pi} + 1 = 0")
    print(png, f"{w:.1f}x{h:.1f}pt", note or "pdflatex")
