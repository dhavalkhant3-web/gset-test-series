# GSET Workbench V1.11 — Figures and mathematical equations

New pipeline step `figures_and_math` (after `recover_and_resolve`), automatic for every PDF with a text layer.

## Figures (diagram / graph / photo)
* The question's area on the page is found: from its number to the next question in the same column
  (two-column pages handled; continues onto the next page when the question does).
* Embedded images and vector drawings inside that area are **cropped from the official PDF** (200 dpi PNG,
  `data\figures\`). Page borders, rules and underlines are ignored. Nothing is redrawn — the crop is the official figure.
* A snapshot of the whole question as printed is also saved (`<id>_question.png`).
* A question that mentions a figure is auto-approved only when its figure was found and attached;
  otherwise it is an exception ("figure could not be located").

## Mathematical notation
* Text is rebuilt from font size and baseline, so x² / H₂O / 10⁻³ stay correct (plain text gets Unicode),
  and a LaTeX version is stored (`x^{2}`, `H_{2}O`) for the app's math renderer.
* Symbol-font letters are mapped to Greek (α β γ Δ μ π σ …) and symbols (× ÷ ± ≤ ≥ → ∞ √ ∫ ∑ °).
* Built-up formulas (fraction bars, ∫, ∑, √) are marked `complex`: the text is left untouched and the
  question snapshot is attached, so the app shows the formula exactly as printed.
* Text is replaced only when the rebuilt version agrees ≥ 97 % with the extracted one, never on approved or
  human-edited questions.

## Export (added to each question when present)
```json
"media": {
  "figures": ["figures/<id>_p1_f1.png"],
  "question_image": "figures/<id>_question.png",
  "question_latex": "If x^{2} = 16 ...",
  "options_latex": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "math": "none | inline | complex"
}
```
The PNG files are copied to `data\exports\figures\` next to the JSON files — copy that folder into the app together with the JSON.

**For the Flutter app:** show `media.figures` below the question text; if `math == "complex"` show
`media.question_image` instead of the text; for `inline` you can render `question_latex` with a LaTeX widget
(e.g. flutter_math_fork) or just show `question` (already Unicode: x², H₂O).

## Limits
* Scanned pages (image only): figures cannot be separated from text; a scanned question that refers to a
  figure stays an exception.
* Database schema 6 → 7 (additive, backup first). API: `GET /api/figures/<file>.png`.
