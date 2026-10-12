# RML Gear Looky — Runbook

Everything you do day to day with the plugin reference site. Commands are PowerShell unless noted; the Bash equivalents are the same words.

## 0. One-time setup

```powershell
cd C:\wp\rml-gear-looky
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"      # jinja2, pyyaml, pillow, pytest
```

## 1. Build and open the site

```powershell
.\launchers\Open-GearLooky.ps1          # builds dist\ then opens dist\index.html in your default browser
```

or by hand:

```powershell
python -m gearlooky build               # incremental: only re-encodes changed screenshots
python -m gearlooky build --clean       # wipe dist\ first (do this after deleting or renaming a plugin)
start dist\index.html
```

The build prints a summary and exits non-zero on any error. Warnings (an image with no config
entry, a plugin with empty bullets) still build.

**Test instance.** To build somewhere other than `dist\` without touching it:
`python -m gearlooky build --out C:\tmp\gearlooky-test` or set `GEARLOOKY_OUT`.

## 2. Add a plugin

1. Drop the screenshot into the right folder: `plugin_screenshot_raw\<Category>\<Plugin Name>.png`
   (png, jpg or webp). The file name becomes the default display name.
2. `python -m gearlooky scaffold` — appends a stub entry to `config\categories\<category-slug>.yaml`
   with `name`, `image`, and empty `tech:` / `uses:` lists. Existing entries are never touched.
3. Open that YAML and fill in `maker`, 3–5 `tech` bullets, 3–5 `uses` bullets.
4. `python -m gearlooky build` and refresh the browser.

## 3. Update a screenshot

Replace the file in `plugin_screenshot_raw\<Category>\` keeping the same file name, then
`python -m gearlooky build`. The image pipeline notices the newer source and re-encodes only that
one. If you change the file name, update `image:` in the category YAML too (or run `scaffold`,
delete the old entry, and move your bullets over).

## 4. Add a category

1. Create the folder `plugin_screenshot_raw\<New Category>\` and put at least one screenshot in it.
2. `python -m gearlooky scaffold` creates `config\categories\<new-category>.yaml` with the folder
   name and stub plugin entries. Add a one-line `blurb`.
3. Build. The category appears alphabetically on Home and in the drawer.

## 5. Rename or remove a plugin

- **Rename:** change `name:` in the YAML (the `#slug` changes with it — old deep links break, which is fine for a local site).
- **Remove:** delete the screenshot and its YAML entry, then `build --clean`.

## 6. Check without building

`python -m gearlooky check` runs the validation in `docs/plan.md` §6 and prints every error and warning.

## 7. Tests

```powershell
pytest -q
```

## 8. Styling changes

Design tokens and all layout live in `gearlooky\static\site.css`; drawer behaviour in
`gearlooky\static\drawer.js`; page structure in `gearlooky\templates\`. The DOM contract the
CSS targets is in `docs/plan.md` §4.3 — keep class names stable when editing templates.

## 9. Ship a change (Wolfpack GitHub SOP)

1. File an issue (`create-github-issue` skill), note the number.
2. `git switch develop; git pull; git switch -c feature/<N>-<slug>` (or `fix/`).
3. Edit, `pytest -q`, `python -m gearlooky build --clean`, eyeball `dist\index.html`.
4. Commit with a Conventional Commit and area scope, e.g. `feat(catalog): add Soothe 2`.
5. `gh pr create --base develop …`, squash-merge, delete the branch, label the issue `fixed-on-develop`.

## 10. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `error: category folder "X" has no config` | Run `scaffold`, then add a blurb. |
| `error: image "Y" not found for plugin "Z"` | File name in YAML ≠ file on disk (watch trailing spaces and extension). |
| Plugin shows with no bullets | `tech:` / `uses:` empty — fill them in. |
| Drawer forgot its collapsed state | It's stored in the browser's `localStorage` per origin; `file://` pages share one, a private window starts fresh. |
| Images look soft | Raise `image.max_width` in `config\site.yaml` and `build --clean`. |
