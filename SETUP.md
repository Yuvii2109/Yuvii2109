# Profile setup

This repo (`Yuvii2109/Yuvii2109`) is the GitHub profile README. Every visual is a hand-built SVG drawn in the
style of https://yuvraj-sachdeva.is-a.dev/.

## What's where

| Path | What it is |
|---|---|
| `README.md` | The profile page. It's mostly linked SVG images. |
| `assets/*.svg` | Generated images, committed. Don't edit them by hand: rebuild them instead. |
| `design/` | Python sources: `kit.py` (tokens and primitives), `fonts.py` (font embedding), `components/*.py` (one file per section). |
| `design/pulse.py` | Fetches the GitHub GraphQL snapshot and computes the stats. Also draws the compact "GitHub pulse" stats card. |
| `design/live/*.py` | The other live cards: `arcade.py` (contribution radar), `pins.py` (pinned repos), `activity.py` (last 3 months). |
| `design/render_live.py` | Fetches once and writes every live card, plus `pins.json`, into one folder. |
| `design/sync_readme.py` | Rewrites the `<!-- PINS:START -->` block in `README.md` so the pin cards link to your current pins. |
| `.github/workflows/profile.yml` | Daily job: renders the live cards to the `output` branch and commits the pin links if your pins changed. |

## First publish

1. Push to the default branch. The push touches `design/**`, so the **Refresh profile** workflow starts by itself.
   You can also run it from **Actions → Refresh profile → Run workflow**.
2. That run creates the `output` branch. The live cards in section 06 (radar, stats, pins, activity) show as broken
   images until the run finishes, which takes about 2 minutes.
3. If the run can't push, check **Settings → Actions → General → Workflow permissions** and allow read and write.
4. Private-repo contributions only count if you turn on **Profile → Contribution settings → Private contributions**
   on GitHub. With it off, the API (and your public profile) shows public activity only.
5. Optional: add a repository secret `PULSE_TOKEN` (a classic personal access token with the `read:user` scope).
   The workflow uses it instead of the built-in token when it exists.

## Editing

Requires Python 3.12 (what CI uses) and `pip install fonttools brotli uharfbuzz`.

```sh
python design/build.py            # rebuild every asset
python design/build.py stack      # rebuild one component (design/components/stack.py)
python design/preview.py assets/stack.svg --theme both   # PNG preview in design/.preview/ (needs Chrome)
```

- Text and facts live at the top of each component file. For example, the "daily drivers" highlighted in the
  stack card are the `DRIVERS` set in `design/components/stack.py`.
- Fonts (Mona Sans, Fraunces, Atkinson Hyperlegible Mono, all SIL OFL) download into `design/.cache/` on first build.
  Each SVG embeds a subset, because GitHub blocks external fonts inside images.
- The light-theme header variants (`assets/h-*-light.svg`) are swapped in by the `<picture>` blocks in the README.
- `preview.py` captures animations at their first frame. To see motion, open the SVG in a browser.

## Live cards

```sh
# fetch once, render all live cards (arcade, pulse, pins, activity) and pins.json
GITHUB_TOKEN=$(gh auth token) python design/render_live.py --login Yuvii2109 --out-dir /tmp/live --save-json /tmp/snap.json
python design/render_live.py --from-json /tmp/snap.json --out-dir /tmp/live --only arcade   # offline, one card
python design/sync_readme.py --pins /tmp/live/pins.json                                    # update README pin links

# the standalone pulse card (full version with its own calendar, or --compact as in the README)
python design/pulse.py --from-json /tmp/snap.json --out /tmp/pulse.svg [--compact] [--exclude-lang none]
```

- Pinned repos come from your profile's pins. Change them on GitHub; the next daily run redraws the cards and
  rewrites the README links. Private pins are skipped.
- A new card is just a new `design/live/<name>.py` with `render(s) -> {"<name>.svg": svg}`; files starting
  with `_` are ignored.

Jupyter Notebook is left out of the language bar by default, because stored cell outputs inflate its byte count.
