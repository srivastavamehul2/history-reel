---
name: history-reel
description: Makes a finished 30-second vertical video (YouTube Short, Instagram Reel) that tells a true story in Hindi/Hinglish, with natural AI narration, real AI video shots, captions, scored music and sources, entirely on the user's own Windows PC for free. Works in three steps with the user's approval at each one - idea, then script, then reel. Use this whenever the user asks for a reel, Short, "video on" a historical place, person, event, monument, invention, mystery or exam topic (UPSC, BPSC, NCERT), wants "the next episode", an idea or script for a Short, or a change to a reel made this way, even if they do not name the skill.
---

# History reel

Reply in the user's own language and style (English, Hindi or Hinglish). Three steps, and the user says yes at the end of each before the next begins:

1. **Idea** - what the story is and why anyone would stop scrolling
2. **Script** - every spoken line, every picture, every fact with its source
3. **Reel** - built in one go, checked, delivered, then approved or changed

The gates exist because of cost. A changed idea costs a minute, a changed script costs five, and a changed reel costs half an hour of the user's graphics card. The first reel made this way was rebuilt four times, because nobody had agreed the script. So **end your turn at each gate** with the thing to approve and one question. Do not record, paint or film anything before the script is approved, even if the idea seems obvious. If the user hands you a finished script, go straight to gate 2: check it, improve it, show it, ask.

`R` below means `python <this skill's folder>/scripts/reel.py`. Run `R library` once at the start: if it fails, read [references/setup.md](references/setup.md) first.

## Step 1: Idea

Search first (two or three searches in one go), because the best hook is usually a true detail most people have never heard. Then offer **three angles**, two or three lines each:

- **Hook:** the first spoken line. It says who or what this is about and opens a question.
- **Turn:** the surprising true fact the story bends on.
- **Ending:** the feeling it leaves.
- **Shakiest fact**, honestly.

Say which one you would make and why. Ask which one to write. Stop.

## Step 2: Script

**Aim for 30 to 35 seconds: 65 to 80 spoken words, 6 to 8 lines, 10 to 15 shots.** What separates a script this audience loves from one it swipes past:

- **The subject is the hero.** A narrator (a page, a brick, a coin) may be the witness who tells it, never the one whose adventures we follow. An early reel told a page's own escape story and had to be thrown away: it was meant to be about the university the page came from.
- **Clear on first hearing.** The first line says who is speaking and about what. Every name, place and date is explained in the voice or on screen at that moment. A viewer hears it once, at speed, with half their attention.
- **Each line causes the next.** Put "phir", "par", "isliye" between lines in your head; if only "aur" fits, the order is wrong.
- **Emotion comes from contrast**, usually pride and then loss, told through concrete things (a gate, a lamp, an empty wall). Not from adjectives, and not from telling viewers to study, share or feel something.
- **Spoken Hindi**, the kind said across a table. English words people really use are fine (university, library, gate).
- **Never invent an event.** Tradition gets "kehte hain", a guess gets "shayad", and a number with no source is left out. If historians disagree, say the part they agree on. Name attackers plainly and do not comment on communities.

Then test it on a stranger, because you already know the story and can no longer hear what is missing. If you can start a subagent, give it only the spoken lines and the on-screen text, tell it to use no tools and to be a tired 20-year-old hearing it once, and ask what was unclear, where it would swipe, and what it felt. Fix what it finds, and test again if a line changed. This takes seconds and has caught a real problem every time.

Show the user:

| | Voice | Picture |
|---|---|---|
| 1 | spoken line (Roman Hindi) | what is on screen |

then the length, a short **Facts** list (sourced / tradition / not confirmed, with links), and any choice you want them to make. Ask for approval. Stop.

## Step 3: Reel

Read [references/spec.md](references/spec.md) (the one file that describes a reel) and [references/pictures.md](references/pictures.md) (how to describe pictures and movement so they work the first time). Then:

```
R new SLUG              creates reel-studio/projects/SLUG/reel.json from a finished example: replace its contents
R words SLUG            numbers every Hindi word, for captions and shot times
R plan SLUG             finds mistakes and estimates length, costs nothing
R voice SLUG            2-4 min   records 3 takes of each passage, judges them, cuts the best
R pictures SLUG         ~20 s a shot, then a contact sheet
R clips SLUG            ~1 min a shot, then contact sheets
R build SLUG            ~2 min    captions, music, render, checks, phone copy
```

Run anything over two minutes in the background and write the post kit meanwhile. Everything is cached, so repeating a command only redoes what changed. One graphics card means one of these at a time.

**Look at every sheet before moving on.** The scripts cannot see. After `pictures`, open the sheet and reject wrong period, modern clothes, wrong architecture, wrong object: a bad picture wastes a minute of video. After `clips`, look for hands or people that appear from nowhere, melting faces, objects that change shape. Fix one shot with a better description and `R pictures SLUG shot` or `R clips SLUG shot`; if only the start of a clip is good, keep it with `"use": [0, 45]`. After `build`, open `out/check.jpg` and read what the recogniser heard in each line.

Check `R library` before inventing a shot: a clip that already exists costs nothing. Save new ones that could serve again: `R keep SLUG shot "what it shows"`.

Deliver `out/SLUG-phone.mp4` (send the file if you can; it stays under 25 MB) and give the path of the full-quality `out/SLUG.mp4` for uploading. Say plainly:

- what you could not check. You cannot hear: name the seconds worth a listen, such as unusual names
- that the pictures are AI and the platform's "altered or synthetic content" question should be answered yes
- which facts are tradition

Ask whether to change anything. Most changes are cheap: captions, titles, music, order and trims need only `build` (2 min); a changed line needs `voice` then `build`; a changed shot needs that shot then `build`.

Once approved, write `out/POST.md`: title, description, pinned comment (a real question about the topic), hashtags, the script, a table of every claim with source and how firm it is, and the licences from [references/setup.md](references/setup.md). Never post anything yourself unless the user asks for exactly that.

## Limits worth respecting

- Historical figures: show them from behind, in silhouette or at a distance. Do not make realistic faces of living or recently living people, and never clone a real person's voice.
- Do not re-create someone else's reel, footage or music.
- Before removing files you did not make, ask.
