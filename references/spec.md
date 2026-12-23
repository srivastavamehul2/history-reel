# reel.json

One file describes the whole reel. `assets/example.json` is a complete, approved 33-second reel; `R new SLUG` copies it, and replacing its contents is faster than writing from nothing.

## Contents
1. Lines (voice and captions) 2. Times 3. Shots 4. Titles 5. Hook and the rest

## 1. Lines

```json
{"id": "F", "mood": "danger",
 "hi": "फिर, ख़िलजी की फ़ौज आई। कहते हैं, लाइब्रेरी तीन महीने तक जलती रही।",
 "caps": [["Phir, Khilji ki@0", "!fauj aayi.!@3"], ["Kehte hain,@5", "!library!@7"]],
 "gap": 0.42}
```

- **id**: A, B, C... one letter each, in order.
- **hi**: what is spoken, in Devanagari. Write numbers and English words in Devanagari too (`छह सौ`, `ऑक्सफ़ोर्ड`). Commas and `...` become pauses, and they matter: a comma before the important word makes the voice lean on it.
- **caps**: caption cards in Roman Hindi. Each card is one or two rows; `@n` is the number of the Hindi word at which that text appears (`R words SLUG` prints the numbers). `*gold*` for the word that matters, `!orange!` for danger, `~blue~` for loss. Two parts of one row appearing separately: `"Main…@9 / *bach gayi.*@10"`. Keep a row under about 24 letters. Move a card that covers something important: `{"rows": [...], "y": 930}` (1560 is low, 930 is the middle, 1400 is normal).
- **mood** drives the music: `calm` one voice, sparse · `wonder` opens out · `tension` held breath · `triumph` the peak · `danger` drums approach · `clash` impact and fire · `loss` wind, empty · `hope` warm, resolved. Neighbouring lines with the same mood become one musical section. A reel wants a shape: calm, wonder, triumph, danger, loss, for example.
- **gap**: silence after the line in seconds (0.28 normally, 1.25 after the last so the ending lands).

Lines are recorded in groups of up to about 26 words, because a voice reading a passage flows and a voice reading single lines sounds stitched. `"passages": [["A","B"],["C"]]` overrides the grouping.

## 2. Times

Everything is tied to words, not seconds, so nothing needs retiming when the voice changes: `start`, `A` (start of line A), `A6` (word 6 of line A), `A.end`, each with an optional `+0.2` or `-0.1`.

## 3. Shots

```json
{"id": "gate", "at": "C", "prompt": "...", "motion": "...", "gain": 1.12, "fx": "dust"}
{"id": "army", "at": "F", "clip": "library/army-torches.avi", "fx": "embers"}
```

- **at**: when it begins (it cuts in slightly early by itself). The first is `start`. Two to four seconds each; under 1 second only inside a fast sequence such as a fire.
- **prompt** and **motion**, or **clip** from the library.
- **use**: `[0, 45]` plays only those frames of the clip. **skip**: seconds to start into the clip, for using one clip twice.
- **gain**: brightness, 1.0 to 1.5. Night scenes need 1.3 to 1.5 on a phone.
- **fx**: `dust` (default), `embers`, `fire`, `none`. **sfx**: `fire`, `wind`, `impact`, `whoosh`.
- **zoom**: `[1.0, 1.05]` drifts in, `[1.06, 1.0]` drifts out. **focus**: `[x, y]` from the bottom left, 0 to 1.
- **fade**: frames of dissolve into this shot, 7 normally, 4 for fast cuts, 16 for a change of time or place.

A clip shorter than its shot is slowed down smoothly. That looks natural for calm shots and wrong for running or fire.

## 4. Titles (upper part of the screen)

```json
{"at": "D3", "until": "E", "big": "3 imaaratein", "small": "TIBETI PARAMPARA KE ANUSAAR"}
{"type": "versus", "at": "E3-0.3", "second": "E3+0.1", "until": "F-0.1", "rows": [["NALANDA","427"],["OXFORD","1096"]], "small": "SHURUAAT, LAGBHAG (SAN)"}
{"type": "count", "at": "F5", "until": "G", "prefix": "Din ", "to": 90, "small": "KEHTE HAIN, 3 MAHINE JALI"}
```

Use them for what the voice leaves out: where, when, how many, and "according to tradition". `top` adds a small line above; `color`: gold (default), white, ice, fire. One title at a time, on screen at least 1.2 seconds.

## 5. Hook and the rest

- **hook**: `{"top", "big", "bottom", "sub"}`. It is on screen in the very first frame, so someone with the sound off knows what this is, and it returns in the last frames so the Short loops.
- **voice**: `Nivedita` (natural, warm, the tested default). Others: Malini (older, deeper, less even), Jahnavi, Vaidehi, Ishwari, Tanushree, and male voices Vasant, Anirban, Siddhant, Abhay.
- **look**: replaces the default ending of every picture prompt, if a different style is wanted.
- **handle**: channel name in the corner. Normally set once for everything in `reel-studio/brand.json`: `{"handle": "@you", "logo": [{"d": "SVG path inside a 100x100 box", "fill": "#fff"}]}`; the logo is optional.
