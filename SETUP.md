# Profile setup

This repo (`Yuvii2109/Yuvii2109`) is the GitHub profile README. Every visual is a hand-built SVG drawn in the
style of https://yuvraj-sachdeva.is-a.dev/.

## What's where

| Path | What it is |
|---|---|
| `README.md` | The profile page. It's mostly linked SVG images. |
| `assets/*.svg` | Generated images, committed. Don't edit them by hand: rebuild them instead. |
| `design/` | Python sources: `kit.py` (tokens and primitives), `fonts.py` (font embedding), `components/*.py` (one file per section). |
| `design/pulse.py` | Builds the live "GitHub pulse" card from the GitHub GraphQL API. |
| `.github/workflows/profile.yml` | Daily job that publishes `pulse.svg` and the contribution snake to the `output` branch. |

## First publish

1. Push to the default branch. The push touches `design/**`, so the **Refresh profile** workflow starts by itself.
   You can also run it from **Actions → Refresh profile → Run workflow**.
2. That run creates the `output` branch. The pulse card and the snake show as broken images until the run finishes,
   which takes about 2 minutes.
3. If the run can't push, check **Settings → Actions → General → Workflow permissions** and allow read and write.
4. Optional: add a repository secret `PULSE_TOKEN` (a classic personal access token with the `read:user` scope)
   so the pulse card also counts private contributions. Without it only public activity is counted.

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

## Pulse options

```sh
GITHUB_TOKEN=$(gh auth token) python design/pulse.py --login Yuvii2109 --out /tmp/pulse.svg
python design/pulse.py --from-json saved.json --out /tmp/pulse.svg     # offline re-render
python design/pulse.py ... --exclude-lang none                         # keep Jupyter Notebook in the language bar
```

Jupyter Notebook is left out of the language bar by default, because stored cell outputs inflate its byte count.
