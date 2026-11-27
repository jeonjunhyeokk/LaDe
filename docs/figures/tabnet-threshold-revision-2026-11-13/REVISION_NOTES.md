# Fig. 1 revision — 2026-11-13

Source: `docs/figures/reference-revision-2026-09-09/fig1-framework.svg`, visually matched to the current sec4 Word figure.

Type: process overview; size: fit, original 1600 × 848; detail: faithful; audience: scientific reviewers.
The user explicitly requested the existing design. Original colors, font size, text anchors, node positions and dimensions, and all connector routes are retained. The 14-node / 13-arrow source topology is retained under the content-only request rather than rearranged to fit a new template. No semantic nodes or connections were dropped.

Changes:
- Main model comparison includes HGB, XGBoost and TabNet; 216 fits = 2 targets × 3 intervals × 4 representations × 3 models × 3 seeds. Threshold fits are not part of this count.
- Three seeds are shown in the node; the caption specifies 42, 7, 2024.
- Daily joint permutation is explicitly scoped to raw + binary, both targets and all three models, 20 repeats per group/seed.
- Daily threshold sensitivity includes all three models and 243 combinations per target/model, three seeds.
- Auxiliary TabNet branch repurposed as the reported daily pickup raw-plus-binary feature-mask analysis; removed old 15-seed / 60-fit scope.
- Neutral grid-wide comparison wording replaces threshold robustness.

The HTML contains the full figure caption; the standalone SVG contains only the figure. Original manuscript and source figures are unchanged. No external fonts or images are required; Arial falls back to Helvetica or Liberation Sans when unavailable.

Validation: packaged self_check.py passed after shortening two labels; verify_geometry.py reported zero findings. Source rectangle, path and marker attributes were compared before export and are identical. SVG export used the packaged export_svg.py helper with system fonts. Fresh visual rendering could not be completed in this environment (Cairo native library unavailable; Quick Look sandbox initialization and headless Chrome failed). The existing source figure was visually inspected; no PNG export is delivered.
