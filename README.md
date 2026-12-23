# history-reel

A [Claude Code](https://claude.com/claude-code) skill that turns a one-line idea into a finished 30-second vertical video about a true story: natural Hindi narration, real moving shots, captions, scored music, and a source for every claim. Everything runs on your own PC, for free.

It works in three steps, and nothing moves forward without your yes:

1. **Idea** - three angles with a hook, a twist and an honest note on the weakest fact
2. **Script** - every line and picture, checked by a fresh "first-time viewer", with sources
3. **Reel** - recorded, painted, filmed, scored, checked and handed to you

## What you need

- Windows 10 or 11
- An NVIDIA graphics card with 8 GB or more
- 16 GB of memory and about 40 GB of free disk space
- Google Chrome, [Claude Code](https://claude.com/claude-code), and these, in PowerShell:

```powershell
winget install OpenJS.NodeJS.LTS
winget install Git.Git
winget install Python.Python.3.13
winget install astral-sh.uv
```

It has been built and tested on one machine: Windows 11 with an RTX 5070 laptop card (8 GB) and 16 GB of memory.

## Install

Open a new PowerShell window:

```powershell
git clone https://github.com/srivastavamehul2/history-reel "$HOME\.claude\skills\history-reel"
python "$HOME\.claude\skills\history-reel\scripts\setup.py"
```

The second command downloads about 23 GB of free AI models plus a few GB of Python packages into `reel-studio` in your home folder. It resumes if interrupted: just run it again. To use another drive, set `REEL_STUDIO` first, for example `setx REEL_STUDIO D:\reel-studio`, and open a new window.

Then put your channel name in `reel-studio\brand.json`:

```json
{"handle": "@yourchannel"}
```

## Use

Start Claude Code anywhere and ask, in English, Hindi or Hinglish:

> Make a reel on the iron pillar of Delhi

> Hampi pe ek 30 second ka Short banao

Expect a few minutes of conversation, then roughly 20 to 40 minutes of your PC working, depending on how many new shots there are. Finished videos are in `reel-studio\projects\<name>\out`.

## Good to know

- The narration is Hindi. On-screen text is Roman Hindi (Hinglish).
- Pictures and video are AI-made and look real. When you upload, say so: YouTube and Instagram both ask.
- Claude cannot hear. It checks every line with speech recognition, but listen once before you post.
- Check the sources yourself before posting. They are listed for every claim.
- Close games and other heavy programs while it works.

## What it is built on

| Part | Project | Licence |
|---|---|---|
| Voice | [Maya 2 Native](https://huggingface.co/maya-research/maya2-native) by Maya Research, with the [Mimi](https://huggingface.co/kyutai/mimi) codec by Kyutai | Apache 2.0, CC BY 4.0 |
| Pictures | [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) | Apache 2.0 |
| Video | [Wan 2.2 TI2V 5B Turbo](https://huggingface.co/quanhaol/Wan2.2-TI2V-5B-Turbo), [TAEHV](https://github.com/madebyollin/taehv) | Apache 2.0, MIT |
| Engine | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) | MIT |
| Sharpening | [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) | BSD 3-Clause |
| Speech checks | [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [DistillMOS](https://github.com/microsoft/Distill-MOS) | MIT |
| Instruments | [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | CC0 |
| Fonts (included) | Fraunces, Manrope | SIL Open Font License |

None of the models are in this repository; setup downloads them from their own pages. The code here is under the MIT licence.
