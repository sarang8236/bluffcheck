# Historical redesign submission (v1.0.0)

The findings below describe the submitted archive before the v1.0.1 audit. The manifest and font registration issues were corrected; see [current audit](docs/REDESIGN_AUDIT.md). Browser layout verification remains pending.

# Design changelog: UI redesign (presentation only)

Version stays **1.0.0**. No Python, API, test, example, config or packaging file was changed.

## Approach
A design-system layer was added over the existing UI instead of rewriting markup. `index.html`, every route, event handler, `data-*` hook and API call are unchanged, so behaviour is unchanged. Tokens live in one `:root` block at the end of `bluffcheck/web/style.css`.

## Design system (from `reference design.html`)
- Surfaces: page `#f5f6f9`, cards `#fff`, secondary `#fafbfc`, borders `#e8eaf0`
- Text: `#14181f`, `#5a6376`, muted `#6b7385` (the reference's `#8f97a8` was darkened slightly for contrast)
- Accent: indigo `#6366f1`, purple `#8b5cf6`, soft `#eef0ff`, ink `#4a4dd6`
- Semantic chips: success / error / warning / info, each with a soft background and a dark ink
- Shape: 16px cards, 10px controls, pill chips, 1px borders, very soft shadows; 264px sidebar, 60px blurred sticky topbar
- Type: Inter (bundled, see below) with a system fallback; the existing Plex Mono is kept for code, paths and logs
- Motion: 140–180ms colour/border transitions only; `prefers-reduced-motion` disables all animation

## What changed
- Sidebar, topbar, page headers, buttons, forms, tables, status pills, bars, empty states, stage tracker, mutation explorer, diffs, logs, heatmap, graph, dialogs (Quick search), toast, and the Overview, New analysis, Projects, History, Findings, Arena, Turbo, AutoFix, Git & CI and Engineering lab screens
- Removed decoration: paper grain, hard offset shadows, tilted cards, rubber-stamp text, spinning orbit, stretching headline hover
- Dark theme kept. The existing Theme button still works; the toggle now switches between the new light design (default) and a matching dark palette
- Mobile: the existing off-canvas sidebar drawer and menu button are kept, so all destinations remain reachable
- Kept as-is: logo, name, all navigation items, all copy

## Modified files (all under `bluffcheck/web/`)
| File | Change |
|---|---|
| `style.css` | Added the design-system layer (tokens + component skins) |
| `arena.css`, `repair.css`, `turbo.css` | Thinner borders, no tilts or hard shadows; module hero banners reskinned |
| `app.js` | One default changed: first-visit theme `'dark'` → `'light'` (stored preference still wins) |
| `anybody.woff2` | Now contains Inter (variable, SIL OFL 1.1). The old display font is no longer used |
| `FONT_LICENSES.txt` | Inter attribution added |

## Deviations and known limits
- **Font filename:** `api.py` only serves allow-listed asset names. Adding `inter.woff2` would have meant editing backend code, so Inter was placed in the existing allow-listed `anybody.woff2` slot. Follow-up: rename it and extend the allow-list in a backend change.
- **`RELEASE_MANIFEST.json`** still holds the old hashes for the 6 changed web files (plus the font). Regenerate it when cutting a release.
- **Not visually verified:** no browser was available, so layouts were not rendered or screenshotted. Selectors were checked against the existing stylesheet only. Expect some small visual fixes on first run, especially on the Engineering lab, Git & CI, heatmap and graph screens.
- Some module screens may still contain small hard-coded colours from their original CSS.
