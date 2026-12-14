# Deck spec reference

A deck is one YAML (or JSON) file. Paths to images are relative to the spec file.
Build: `python scripts/build_deck.py deck.yaml out.pptx`. A full working example is [examples/showcase.yaml](examples/showcase.yaml).

`brief` is ignored by the builder; it holds your plan for the deck. `chrome` is `classic` (72 pt bar, 44 pt title) or `compact` (49 pt bar, 24 pt title).

```yaml
brief:
  outcomes: [...]
  running_example: ...
deck:
  title: Asynchronous Processing
  course: "IF3110 – Web-based Application Development"
  institution: ["School of Electrical Engineering and Informatics", "Institut Teknologi Bandung"]
  footer: "IF3110/Asynchronous Processing"
  date: "23/11/2026"
  chrome: classic
slides:
  - layout: title
    title: Asynchronous Processing
  - ...
```

## Text rules

- `**bold**`, `` `code` `` and `$math$` work inside any text field. Nothing else is parsed.
- `$...$` is inline LaTeX, converted to text runs with real subscripts and superscripts:
  `$\mathbf{v}_m = \boldsymbol\beta_v + \boldsymbol\Omega_v\mathbf{x}_m$`. Bold wrappers (`\mathbf`, `\boldsymbol`, `\bm`) stay bold,
  `\frac{a}{b}` becomes `a/b`, `\sqrt{x}` becomes `√x`, Greek letters and common operators become Unicode.
  Like TeX, the opening `$` must be followed by a non-space and the closing `$` preceded by one; write `\$5` for a literal dollar.
- Anything taller than one line (fractions you want stacked, sums with limits, matrices, aligned systems) belongs in a display
  equation: the `equation` layout or the `equation:` field. Those are compiled with pdflatex and placed as images.
- LaTeX in YAML: use **single quotes** (`'\frac{a}{b}'`) or a block scalar (`|`), never double quotes, where `\f` and `\b` are escapes.
  Inside single quotes write `''` for an apostrophe.
- Quote YAML strings that contain `: `, `#`, `?` at the end of a flow-mapping value, `{`, `[`, or start with `*`, `&`, `!`, `%`, `@`.
  Inside `{...}` flow mappings, quote every value that has punctuation. When in doubt, quote.
- Use `\n` (in double quotes) for a forced line break.
- The builder shrinks text to fit and warns when it reaches the minimum size. A warning means: cut words or split the slide.

## Fields every content slide accepts

| Field | Effect |
|---|---|
| `title` | Bar title; shrinks to fit one line |
| `kicker` | Small uppercase label above the title; makes the bar taller (lab and demo slides) |
| `takeaway` | Bold blue sentence at the bottom; the slide's claim |
| `note` | Yellow tip box: a string, or `{label: Warning, text: ...}` |
| `banner` | Solid blue rounded bar with white centred text (a bridge to the next idea) |
| `source` | Citation line at the very bottom, e.g. `Lauret, 2nd ed., Figure 2.3, p. 29` |
| `notes` | Speaker notes (not shown on the slide) |
| `equation` | Display LaTeX in a blue panel between the note and the banner: a string, or a list of `{tex, label}`. The panel takes at most 45% of the content height |

Extras stack upward from the footer: source, takeaway, note, equation, banner. Each one shrinks the content area.

## Full-bleed layouts

**title**: `title`, optional `subtitle`, `kicker`, `meta` (list of lines; defaults to course and institution).

**section**: `number` ("01"), `title`, `subtitle`. Also used for "Questions?" and "Next session" closers.

**think**: `kicker` ("Experiment 1 · Think"), `question`, `follow`, `pill` (default "Discuss in pairs · 2 min"; `pill: ""` hides it).

## Content layouts

### bullets (alias summary)
Classic big-text list. `size` sets the start size (default 28). Item forms: a plain string is a bullet;
`plain:` is a line without a bullet; `head:` is a bold line without a bullet; `text:` with `sub:` adds second-level bullets.
`image` puts a picture on the right, `split` is the text width share when an image is present (default 0.55), `image_caption` goes under the image.
```yaml
- layout: bullets
  title: Why design an API?
  bullets:
    - plain: "Suppose GET /products returns:"
    - "An **array of products** when products exist."
    - text: "**p95:** 500 ms"
      sub: ["The slowest 5% of requests"]
    - head: "This creates problems because:"
  image: fig/latency.png
  split: 0.45
  image_caption: "..."
```

### figure (alias image)
A cropped book figure or rendered chart with a one-line explanation and citation.
```yaml
- layout: figure
  title: "Layer 1: capabilities before HTTP paths"
  image: fig/capabilities-canvas.png
  caption: "Library example: a member searches for a book, borrows it, and receives a loan confirmation."
  source: "Lauret, 2nd ed., Figure 2.3, p. 29"
```

### columns (alias compare)
Two or three panels. `tone`: `plain` (light blue, default), `bad` (red, prefixed ✗), `good` (green, prefixed ✓), `solid` (blue, white text).
Panels shrink to their content unless `stretch: true`. A column may hold `code` + `lang` instead of bullets.
```yaml
- layout: compare
  title: Allowlist CSP vs strict CSP
  columns:
    - {title: Allowlist CSP, tone: bad, bullets: ["Trusts **hosts**: easy to bypass."]}
    - {title: "Strict CSP (recommended)", tone: good, subtitle: "Nonce based", bullets: ["Trusts **individual scripts**."]}
  takeaway: Trust scripts, not hosts.
```

### table
Blue header row, banded rows, first column bold (`bold_first: false` to turn off). Widths follow content unless `widths: [2, 3, 3]`.
Keep it to about 6 rows and 4 columns; split bigger tables.
```yaml
- layout: table
  title: Queue broker or log broker?
  columns: ["", "Queue broker (RabbitMQ)", "Log broker (Kafka)"]
  rows:
    - [After a message is handled, Removed once acknowledged, Stays in the log until retention expires]
    - [Replay old events, Not by default, "Yes, reset the consumer offset"]
```

### code
One or more code blocks on the left, numbered `points` or `bullets` on the right (omit both for full-width code).
`theme: dark` for terminal commands. `split` sets the code width share (default 0.56).
```yaml
- layout: code
  title: Fixing XSS
  blocks:
    - title: DOM (JavaScript)
      lang: javascript
      code: |
        // ✗ parses HTML: <img onerror=…> runs
        el.innerHTML = "Hello " + name;
        // ✓ treated as plain text
        el.textContent = "Hello " + name;
  points:
    - {title: Encode for the context, text: "HTML body, attributes, JavaScript and URLs each need their own escaping"}
  banner: "One missed spot is enough.  **What if we miss one?**  → Content Security Policy"
```
Single block shorthand: `code`, `lang`, `code_title`. Languages: any Pygments name (go, javascript, html, php, sql, bash, http, yaml, json).

### points
Numbered circles with a bold title and one-line explanation. Good for principles, fixes, rules. Optional `image` on the right, `numbered: false`.
```yaml
- layout: points
  title: Data protection principles
  items:
    - {title: Purpose limitation, text: Use data only for the purpose you declared.}
```

### steps
Two to five numbered cards left to right with chevrons. The last card is solid blue (`highlight: 0..n-1` to change, `highlight_last: false` for none).
Optional `code` + `lang` block below.
```yaml
- layout: steps
  title: Rolling out CSP safely
  items:
    - {title: Report-Only, text: "Send Content-Security-Policy-Report-Only. Nothing breaks."}
    - {title: Enforce, text: "Switch to Content-Security-Policy."}
```

### cards (alias agenda)
Grid of cards (auto 1 to 4 columns, or `cols`). `highlight: [indices]` makes cards solid blue. `agenda` adds 01, 02 numbering.
Cards shrink to content unless `stretch: true`.
```yaml
- layout: agenda
  title: Agenda
  items: [{title: Why web app security is your job}, {title: "OWASP Top 10:2025 – the roadmap"}]
  highlight: [1]
```

### flow
Boxes and arrows laid out automatically in layers (left to right, or `direction: TB`). Never give coordinates.
- `nodes`: `id`, `label` (bold), `sub` (second line), `kind`: `light` (default), `solid` (the key component), `alert` (failure), `ok` (success), `ghost` (dashed, optional/external), `muted`. Force a column with `layer: N`.
- `edges`: `from`, `to`, optional `label` (blue pill), `dashed`, `back: true` for a return arrow that should not push layers. If `edges` is omitted, nodes are chained in order.
- `groups`: `{label, nodes: [...]}` draws a container behind nodes in the same column or row.
- Fan-out (one to many), fan-in, pipelines and state machines all work. Keep it to about 8 nodes and 3 to 5 layers.
```yaml
- layout: flow
  title: Producer, broker, consumer
  nodes:
    - {id: p, label: PRODUCER, sub: creates a message}
    - {id: b, label: BROKER, sub: stores and routes, kind: solid}
    - {id: c, label: CONSUMER, sub: handles the message}
  edges:
    - {from: p, to: b, label: publish}
    - {from: b, to: c, label: deliver}
  takeaway: The producer does not need to know when the consumer runs.
```

### mapping
Problem to solution rows: red outlined box, arrow, blue box, explanation.
```yaml
- layout: mapping
  title: Five reasons teams move to microservices
  headers: {from: "Year-3 pain", to: "What microservices offer"}
  rows:
    - {from: Teams block each other, to: Team autonomy, text: Each team owns a few services end to end.}
```

### statement
A big quoted claim, optional attribution, optional cards underneath.
```yaml
- layout: statement
  title: It is mostly about organization
  quote: "Microservices buy you options."
  by: James Lewis
  items: [{title: "Technical pain?", text: "..."}, {title: "Organizational pain?", text: "..."}]
  highlight: [1]
```

### lab
Hands-on slide: numbered steps with dark command blocks and a Predict panel.
```yaml
- layout: lab
  kicker: "Experiment 1 · Run"
  title: "Blocking: the client waits"
  steps:
    - {title: Start the sync scenario, code: "docker compose --profile sync up --build"}
  predict: {text: "Of 30 users, how many get **200**? What happens to the rest?"}
  link: "Lecture link: “When HTTP waits” (slide 4)"
```

### equation
Display math compiled with pdflatex (amsmath, amssymb, bm, xcolor) and placed as a transparent PNG on a blue panel.
All equations on a slide share one size, capped by `size` (default 40 alone, 32 to 34 with text) and shrunk to fit width and height.
```yaml
- layout: equation
  title: Scaled dot-product self-attention fits in one line
  equations:
    - tex: '\mathrm{Sa}[\mathbf{X}] = \mathbf{V}\cdot\mathrm{Softmax}\left[\frac{\mathbf{K}^T\mathbf{Q}}{\sqrt{D_q}}\right]'
      label: "Eq. 12.9: Softmax runs over each column independently"
  bullets:
    - '$\mathbf{K}^T\mathbf{Q}$ is $N \times N$: one dot product per key and query pair'
    - 'Dividing by $\sqrt{D_q}$ keeps the softmax away from saturation'
  source: "Prince, Understanding Deep Learning, eq. 12.9, p. 214"
- layout: equation
  title: The same layer written as four updates
  side: right
  split: 0.6
  equations:
    - tex: |
        \begin{aligned}
        \mathbf{X} &\leftarrow \mathbf{X} + \mathrm{MhSa}[\mathbf{X}] \\
        \mathbf{X} &\leftarrow \mathrm{LayerNorm}[\mathbf{X}]
        \end{aligned}
      label: Eq. 12.13
  points:
    - {title: Residual, text: "The input is added back after each block."}
```
`equations` takes one string or a list of strings or `{tex, label}`. Without `bullets`/`points` the equations fill the slide.
`side: below` (default) puts text under the panel; `side: right` puts it beside, with `split` as the panel's width share.
Write the body of a math environment only: no `$`, no `\[ \]`. Multi-line systems use `aligned`, `cases`, `pmatrix`.
If pdflatex is missing or fails, the builder falls back to matplotlib mathtext and warns; mathtext lacks `aligned` and `\bm`.

### blank
Chrome only. Rarely useful.

## Choosing a layout

| Content | Layout |
|---|---|
| Definition plus 3 to 5 properties | bullets, or points when each property needs a sentence |
| Process, pipeline, request path, architecture | flow |
| Ordered procedure, rollout, algorithm phases | steps |
| Two options, before/after, wrong/right | compare (bad/good tones) or code with two blocks |
| Attribute matrix, comparison of 3+ options | table |
| Problem to fix list | mapping |
| Book plot or dense diagram | figure with source |
| Several parallel ideas | cards |
| Memorable principle or quote | statement |
| Question for the class | think |
| Hands-on exercise | lab |
| Key formula, derivation result, update rule | equation (inline `$...$` for symbols inside sentences) |
