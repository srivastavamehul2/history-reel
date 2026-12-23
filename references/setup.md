# Setup, licences and what to do when something breaks

## Setup (once)

Needs Windows 10 or 11, an NVIDIA card with 8 GB or more, about 40 GB free, Google Chrome, Node.js 22 or newer, git and uv.

1. `python <skill>/scripts/setup.py check` says what is missing and changes nothing.
2. Tell the user it downloads about 23 GB of AI models plus a few GB of Python packages, and get a yes.
3. `python <skill>/scripts/setup.py` in the background. It skips finished parts and resumes downloads, so after an interruption just run it again.
4. Put the channel name in `reel-studio/brand.json`.

Everything lands in `<home>/reel-studio`; set `REEL_STUDIO` to use another place (for example a bigger drive). Nothing is installed system-wide.

## When something breaks

- **Runs out of graphics memory:** only one of voice, pictures, clips, build at a time; close games and other AI tools. The voice model uses nearly all of 8 GB while loading, which is normal.
- **Very slow or a crash while loading:** the PC is short of ordinary memory (16 GB is just enough). Ask the user to close heavy programs.
- **A clip FAILED:** read `projects/SLUG/tmp/<shot>_<n>.log`, then try again; if it repeats, shorten the shot.
- **The wrong take was chosen:** `R voice SLUG AB=42` keeps take 42 for passage AB. The table shows how each was heard.
- **A word is mispronounced:** change its Devanagari spelling to match the sound, or add a comma before it, then run `R voice SLUG` again. Only changed passages are recorded.
- **"closest N dB" under 5** after a build means music near the voice at that second: use a calmer mood on that line.

## Licences to list in every post kit

| Part | Licence |
|---|---|
| Voice: Maya 2 Native by Maya Research (Mimi codec by Kyutai) | Apache 2.0 (CC BY 4.0) |
| Pictures: Z-Image Turbo | Apache 2.0 |
| Video: Wan 2.2 TI2V 5B Turbo; fast decoder TAEHV | Apache 2.0; MIT |
| Sharpening: Real-ESRGAN | BSD 3-Clause |
| Instruments: VSCO 2 Community Edition | CC0 |
| Fonts: Fraunces, Manrope | SIL Open Font License |

These were checked on 23 December 2026. If a model is replaced, check its page again before the user earns money from a video.
