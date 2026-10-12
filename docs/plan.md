# RML Gear Looky — Phase 1 plan

**Status:** approved by the creative director (Claude, acting for Ry) on 2026-10-12 · **Issue:** [#1](https://github.com/wolfpackdata/rml-gear-looky/issues/1) · **Notion project:** RML Gear Looky — Studio Plugin Reference (RML Teamspace)

## 1. Goal

A locally viewed, programmatically built reference book of every plugin in the RML studio.
It exists so that, mid-session, a glance at a page answers "what do I own for this job, and
what is each one good at" — without browsing DAW plugin folders.

Phase 1 = plugins only (the nine folders under `plugin_screenshot_raw/`). Hardware, DAW-native
devices, search, and signal-chain notes are Phase 2 candidates and are out of scope.

## 2. What the user sees

| Page | Content |
|---|---|
| `index.html` (Home) | Table of contents: one card per category — name, plugin count, one-line blurb, a thumbnail strip. Click → category page. |
| `<category>.html` | Endless scroll (one long page, no pagination) of every plugin in the category, alphabetical by display name. Each plugin is a two-column section: **screenshot left at 67 % width**, **text right at 33 %** — plugin name, maker, a *Tech* bullet list (high-level technical character: circuit type, topology, colour) and a *Best for* bullet list (brief use cases). Each section has `id="<plugin-slug>"` so it is deep-linkable. |
| Side drawer (every page) | Fixed to the **right** edge, collapsible to a slim rail, state remembered per browser. **Home** at the top — hover does nothing. Below it every category **alphabetically**. Hover (or keyboard focus) on a category opens a flyout listing that category's plugins; clicking a plugin goes to `<category>.html#<plugin-slug>`; clicking the category name goes to the top of `<category>.html`. The current category and current plugin (via `:target`) are highlighted. |

No top navigation bar. No network dependency — every page opens from `file://` with fonts,
CSS, JS and images local to `dist/`.

## 3. Stack decision — Python

**Python 3.12+** with `jinja2` (templates), `pyyaml` (config), `pillow` (image pipeline), `pytest` (tests).

Why Python over TypeScript: the job is "read config, resize images, render templates" — no
client framework, no bundler, no `node_modules`, and the only runtime JavaScript is a
~60-line vanilla drawer script that ships as a static file. Python keeps the build to one
command with three dependencies, matches the `setmaster` backend already on this machine, and
Pillow makes the screenshot pipeline (resize, WebP) a one-liner. Nothing in the deliverable
benefits from TypeScript's type system because there is no application code running in the
browser beyond the drawer.

## 4. Architecture

```
rml-gear-looky/
├── plugin_screenshot_raw/<Category>/<Plugin>.png   # SOURCE images — the folder name is the category
├── config/
│   ├── site.yaml                                   # title, paths, image settings
│   └── categories/<category-slug>.yaml             # one file per category: plugins + bullets
├── gearlooky/                                      # the generator (python -m gearlooky …)
│   ├── __main__.py   cli.py   config.py   build.py   images.py   slug.py   scaffold.py
│   ├── templates/    base.html.j2  index.html.j2  category.html.j2  _drawer.html.j2  _plugin.html.j2
│   └── static/       site.css  drawer.js  rml-mark.svg
├── dist/                                           # BUILD OUTPUT (git-ignored)
│   ├── index.html  <category-slug>.html
│   └── assets/{css,js,img/<category-slug>/<plugin-slug>.webp}
├── launchers/  Open-GearLooky.ps1  open-gearlooky.sh   # build then open dist/index.html
├── tests/
└── docs/  plan.md  runbook.md
```

### 4.1 Config design (the files a human edits)

`config/site.yaml`

```yaml
title: RML Gear Looky
subtitle: Studio plugin reference
source_dir: plugin_screenshot_raw      # category folders live here
output_dir: dist                       # overridable: --out / GEARLOOKY_OUT
image:
  max_width: 1600                      # px; larger screenshots are downscaled, smaller left alone
  format: webp                         # webp | png | original
  quality: 85
```

`config/categories/<category-slug>.yaml` — one per folder. The **folder name is the source of
truth for the category**; the YAML adds the human copy.

```yaml
name: Compressors & Limiters           # must equal the folder name under source_dir
blurb: Dynamics — from transparent peak control to full-colour vintage squash.
plugins:
  - name: FabFilter Pro-C 2            # display name; also seeds the #slug
    maker: FabFilter
    image: FabFilter Pro-C 2.png       # file name inside the category folder
    tech:
      - Digital, 8 styles (Clean, Classic, Opto, Vocal, Mastering, Bus, Punch, Pumping)
      - Look-ahead, oversampling, external sidechain with EQ, mid/side
    uses:
      - Transparent vocal and bus control
      - Surgical, visual gain-reduction work
```

Rules the build enforces (see §6): every image in a folder has an entry; every entry's image
exists; names are unique within a category; a folder with no YAML is an error that
`scaffold` fixes.

### 4.2 Build pipeline

1. Load `site.yaml`; discover category folders under `source_dir`; load each category YAML.
2. Validate (§6). Errors stop the build; warnings print and continue.
3. Derive slugs: category slug from the folder name, plugin slug from the display name
   (ASCII, lowercase, hyphenated, de-duplicated with a numeric suffix if needed).
4. Image pipeline: for each plugin, downscale to `max_width` if wider, write
   `dist/assets/img/<category-slug>/<plugin-slug>.<ext>`. Skipped when the output is newer
   than the source (incremental); `--clean` wipes `dist/` first.
5. Render `index.html`, one `<category-slug>.html` per category, copy `static/` to
   `dist/assets/`.
6. Print a summary: categories, plugins, images converted/skipped, warnings.

CLI: `python -m gearlooky build [--out DIR] [--clean]`, `python -m gearlooky check` (validate
only), `python -m gearlooky scaffold` (add stub entries for new images / new folders, never
overwrites existing entries). Exit code non-zero on any error.

### 4.3 DOM contract (what templates emit and the CSS/JS targets)

The designer owns `static/`, the front-end dev owns `templates/`; both build to this contract.

```html
<body class="page page--home|page--category" data-category="<category-slug>">
  <main class="content">
    <!-- home -->
    <header class="hero"><img class="hero__mark" src="assets/rml-mark.svg" alt=""><h1 class="hero__title">…</h1><p class="hero__subtitle">…</p></header>
    <section class="toc">
      <a class="toc__card" href="<slug>.html">
        <h2 class="toc__name">…</h2><span class="toc__count">12 plugins</span>
        <p class="toc__blurb">…</p>
        <div class="toc__thumbs"><img class="toc__thumb" …></div>
      </a>
    </section>
    <!-- category -->
    <header class="category-header"><h1 class="category-header__title">…</h1><span class="category-header__count">…</span><p class="category-header__blurb">…</p></header>
    <article class="plugin" id="<plugin-slug>">
      <figure class="plugin__figure"><img class="plugin__image" src="assets/img/<cat>/<slug>.webp" alt="…" loading="lazy"></figure>
      <div class="plugin__details">
        <h2 class="plugin__name">…</h2><p class="plugin__maker">…</p>
        <h3 class="plugin__label">Tech</h3><ul class="plugin__list plugin__list--tech"><li>…</li></ul>
        <h3 class="plugin__label">Best for</h3><ul class="plugin__list plugin__list--uses"><li>…</li></ul>
      </div>
    </article>
  </main>
  <aside class="drawer" id="drawer" data-state="open|collapsed">
    <button class="drawer__toggle" type="button" aria-controls="drawer" aria-expanded="true" aria-label="Collapse navigation">…</button>
    <nav class="drawer__nav">
      <a class="drawer__home" href="index.html">Home</a>
      <ul class="drawer__categories">
        <li class="drawer__category [drawer__category--current]">
          <a class="drawer__category-link" href="<cat>.html">Compressors &amp; Limiters</a>
          <ul class="drawer__flyout">
            <li><a class="drawer__plugin-link" href="<cat>.html#<slug>">FabFilter Pro-C 2</a></li>
          </ul>
        </li>
      </ul>
    </nav>
  </aside>
  <script src="assets/js/drawer.js"></script>
</body>
```

Behaviour: the flyout opens on `:hover` and `:focus-within` of `.drawer__category` (CSS only);
`drawer.js` only toggles `data-state` and persists it in `localStorage("gearlooky.drawer")`.
`.content` gets right padding equal to the drawer width so the drawer never covers a plugin.
`.plugin` is a CSS grid `2fr 1fr` (67/33) with `scroll-margin-top` so `#slug` lands cleanly.

### 4.4 Visual language — from `setmaster`

Taken verbatim from `setmaster/frontend/src/styles/tokens.css` (dark only): surfaces
`#0a0a0a / #141414 / #1a1a1a / #232323`, selection `#2a4a7f`, border `#2a2a2a`; text
`#e6e6e6 / #9c9c9c / #5e5e5e`; accents orange `#ff6a00` (attention) and blue `#3d7bfd`
(focus, links); brand purple `#9b5cff` / coral `#ff5c5c` for section headings; Inter for UI
with system fallback (fonts are not bundled — `"Inter", "Segoe UI", system-ui, sans-serif`);
NI label style (11 px uppercase, 0.06 em tracking) for `Tech` / `Best for` labels and the
drawer's category list; 4 px spacing scale; 6 px panel radius; popover shadow only on the
flyout. The RML mark is `setmaster3/docs/design/brand/rml-mark.svg`, copied into `static/`.

## 5. Team and routing

| Seat | Owns | Model |
|---|---|---|
| Creative director (orchestrator) | plan, runbook, `site.yaml`, decisions, Notion, git | — |
| Graphic designer | `gearlooky/static/site.css`, `drawer.js`, design notes | Opus |
| Front-end dev | `gearlooky/*.py`, `templates/`, `tests/`, launchers, `pyproject.toml` | Opus |
| Producer / engineer (content) ×2 | `config/categories/*.yaml` — the tech and use-case bullets | Opus |
| QA (a different agent from the implementers) | build, browser check, acceptance criteria | Opus |

## 6. Validation rules

| Condition | Severity |
|---|---|
| Category YAML `name` ≠ folder name | error |
| Folder with no category YAML | error (`scaffold` creates it) |
| Plugin `image` missing on disk | error |
| Image on disk with no plugin entry | warning + rendered as a stub with no bullets (`scaffold` adds the entry) |
| Duplicate plugin name in a category | error |
| Two names that reduce to the same slug | warning; the second gets a `-2` suffix |
| `tech` or `uses` empty | warning |
| Unsupported image extension (not png/jpg/jpeg/webp) | warning, file ignored |

## 7. Acceptance criteria (fixed — from issue #1)

1. `python -m gearlooky build` produces `dist/` with `index.html` and one page per category, exit 0.
2. Every image under `plugin_screenshot_raw/` appears exactly once on its category page with tech and use-case bullets.
3. Section layout is 67 / 33 on desktop widths.
4. Right drawer: collapsible; Home first; categories alphabetical; hover → plugin flyout; plugin click → `#slug`; category click → page top; Home hover does nothing.
5. Pages open from `file://` with no server and no network.
6. Build validates config vs. the image folder per §6.
7. `docs/plan.md` and `docs/runbook.md` exist and cover add-a-plugin, update-a-screenshot, rebuild.

## 8. Decisions log

- **D-001** Python over TypeScript — §3.
- **D-002** `dist/` is git-ignored; the launcher rebuilds in seconds and the raw screenshots are already in the repo, so committing optimized copies would double image storage for no gain.
- **D-003** Raw screenshots are committed as the content source (≈58 MB, private repo, no LFS yet). If the folder passes ~250 MB, move to Git LFS.
- **D-004** WebP at quality 85, max 1600 px wide, for the served images. Chromium and Safari render WebP from `file://`; the source PNGs stay untouched.
- **D-005** Fonts are not bundled. Inter is used when installed, otherwise the system UI font. Bundling is a Phase 2 nicety.
- **D-006** Flat `dist/` (category pages beside `index.html`) so relative links are identical on every page.
- **D-007** Flyout is CSS-driven (`:hover` / `:focus-within`); JS only persists collapse state — keeps the site working with JS disabled except for remembering the drawer.
- **D-008** CI workflow deferred to a follow-up issue — adding CI is a risk-tiered change that needs the AI-review stage, which would block this delivery.
- **D-010** `check`/`build` take `--config`, `scaffold` takes `--dry-run`, relative `--out` resolves from the repo root, and `--clean` refuses to delete a folder containing the repo, the config, or the source images — guard rails the dev added; documented here so the runbook stays true.
- **D-009** The Notion RML Tasks DB has no `AI Done` status; tasks Claude finishes are left at `In progress` with a completion comment rather than set to `Done`, which the SOP reserves for Ry.
