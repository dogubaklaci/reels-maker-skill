---
name: reels-maker
description: Make vertical short videos (Instagram Reels, TikTok, YouTube Shorts; 1080x1920 MP4) on any topic with voiceover, original music and sound effects, each with its own visual style. Use when the user asks for a reel, short, vertical video, or a script for one.
license: MIT (see LICENSE). Piper and voice models are downloaded separately under their own licenses.
---

# Reels maker

Produces a finished **MP4 (1080×1920, 30 fps, voiceover + original music + SFX, −14 LUFS)** plus the **HTML animation** it was filmed from, for any topic and any language Piper has a voice for.
Everything is drawn in code (HTML/CSS/JS/SVG), narrated with offline Piper TTS and scored with synthesized music: no stock footage and nothing copyrighted.

Pipeline: **script → lines.json → voice.py (clips + exact cue times) → scene.html (animation timed to the cues) → shoot.py (check frames) → mix.py (music+SFX+voice) → render.py (MP4)**.
The animation is built *after* the voice, so every word, number and card lands on the syllable that says it.

## 0. Setup (once per session, ~1 min)
```bash
S=<this skill dir>/scripts
bash $S/setup.sh                          # deps + en_US-ryan-high (male) + en_US-lessac-high (female)
bash $S/setup.sh tr_TR-fahrettin-medium   # any other Piper voice by name
```
- Voice names: `curl -s https://raw.githubusercontent.com/rhasspy/piper/master/VOICES.md` (pick `lang_REGION-name-quality`). Download comes from the sherpa-onnx GitHub release `tts-models` because Hugging Face is usually blocked.
- Tested: en_US-ryan-high (male, energetic), en_US-lessac-high (female, clear), tr_TR-fahrettin-medium & tr_TR-dfki-medium (deep male), tr_TR-fettah-medium (higher male).
- Fonts are pulled from npm `@fontsource/*` automatically at build time.

## 1. Brief → script (confirm with the user before producing, unless they gave a final script)
Ask only what's missing: topic, language, length (default 45–60 s), audience/tone, handle for the CTA (else `@yourhandle`), voice gender.
Universal structure (adapt beats to the topic; storytelling, tips list, myth-vs-fact, explainer and countdown all fit it):
| time | beat | rule |
|---|---|---|
| **0–3 s** | **HOOK** | ALWAYS. One sharp line or question + a visual slam. Spoken hook must end before 3.0 s (check cues). |
| 3–10 s | Setup | Name the problem/idea/story |
| 10–35 s | Substance | A concrete example, story or 2–4 items revealed one by one |
| 35–50 s | Turn / takeaway | Insight, reflection, solution the viewer can use |
| last 3–6 s | Close | Punchline that reframes + optional CTA ("Follow for…", "Save this", "Comment…") |
- ~140–160 spoken words ≈ 60 s (≈2.6 words/s). On-screen text is SHORTER than the voiceover.
- Deliver the script as time · on-screen text · voiceover, plus 2 alternative hooks and a caption with hashtags. Add a short disclaimer where the topic needs one (finance, health, legal).
- Facts, statistics, dates: search and verify, or present as clearly illustrative. Use the user's own text verbatim if they provide it.

## 2. Pick a LOOK — new for every reel
Read `references/looks.md`. Choose palette, type pair, motion signature, texture and music to fit the topic's mood. **Don't repeat the previous reel's look** unless the user asks for a consistent series. Tell the user the look in one line.

## 3. lines.json — one entry per spoken line
```json
[{"id":"h1","text":"You got a raise. | So why are you still broke?","gap":0.15,"length":0.92},
 {"id":"x1","text":"Then came a nicer apartment. | Plus four hundred.","gap":0.45}]
```
- Write for the ear: spell numbers/years ("four hundred", "nineteen fifteen"), no symbols, emoji or abbreviations.
- `gap` = silence before: 0.15 first line, 0.25–0.35 same scene, 0.6–0.75 new scene, 0.35–0.4 dramatic pause.
- `length` = Piper length_scale: 0.9 hook, 1.0 normal, 1.15–1.3 slow/dramatic.
- ` | ` splits a line → `SUB(id)` = exact time the next part starts (for "plus $400"-style reveals). Short lines = more sync points.

Run `python3 $S/voice.py PROJECT --voice <name>` → `vo/*.npy` + `cues.json` (prints the timeline; check the hook ends < 3.0 s).

## 4. scene.html — the animation
Start from `assets/starter.html` (engine + themeable CSS vars + 4 demo scenes: hook, highlighted statement, timer ring, follow tap). Change the THEME block and fonts to the chosen look, replace the scenes.
Reference implementations to borrow components from (not to copy as a look):
- `examples/ep01-why-youre-always-broke/` — complete 63 s explainer (lines.json, audio_plan.json, scene.html): chart crash hook, kinetic headline, person card with counter, item rows with icons, comparison bars, verdict stamp, focus dimming, numbered question cards, follow tap.
- `examples/reference-cinematic-nusret.html` — history story: SVG silhouettes, stylized map with camera moves, word-by-word captions, waving flag. Predates the cue engine (hard-coded times): port pieces into the starter.
Engine rules (keep):
- **Everything is a pure function of `t`** inside `render(t)`. No CSS animations/transitions/timers: the renderer seeks frame by frame.
- Anchor times only to cues: `C(id)`, `END(id)`, `SUB(id,n)`, `DURATION`. Never hard-code seconds.
- Helpers: `words(el,"text *accent*",t0,stagger,cls,style)` with style pop/rise/slam/fade · `SCENES=[[id,start,end]]` + `TRANSITION` slide/zoom/fade/cut (start a scene ~0.25–0.35 s before its first line) · `up/pop/show` · `prog` + `E.out/inOut/back` · `pw(t,keys)` piecewise values · `money()`.
- Safe zone x 60–1020, y 280–1560. Icons as inline SVG (no emoji). Fonts only via `https://cdn.jsdelivr.net/npm/@fontsource/<family>@5/<weight>.css`.

Build: `python3 $S/build_html.py PROJECT "OUT name.html"` → user-facing HTML + `PROJECT/render.html` (local fonts; warns about missing weights).

## 5. Check before rendering (cheap; a full render costs minutes)
`python3 $S/shoot.py PROJECT 1.0,2.6,12,25,40,58 sheet.jpg`, then Read the sheet. Pick the busiest moment of each scene. Usual bugs:
- generic class names colliding between scenes (`.row`, `.bar`…) → invisible elements; prefix per scene
- text wider than 940 px wrapping/clipping; labels on top of chart lines; badges overlapping numbers; content outside the safe zone
- a blank frame where a scene should be → wrong SCENES boundaries

## 6. Audio — audio_plan.json → `python3 $S/mix.py PROJECT`
Schema in the docstring at the top of `scripts/mix.py`. Styles:
- `"lofi"`: `bpm`, `progression` (`minor_lofi`, `major_lofi`, `dark_minor`, `uplifting`), `music_start` (usually right after the hook), `breaks` (drums out + low-pass for a reflective beat), `light` (sparser drums).
- `"cinematic"`: place pad chords yourself (`chords:[{from,to,notes:["D2","A2",…],gain}]`), plus booms/taiko/heartbeat/sea SFX. For stories, history, drama.
- `"none"`: voice + SFX only.
SFX vocabulary: hook = `riser` → `impact` (+ `glide` down for a crash) · scene change = `whoosh` · good/positive = `ding` · loss = `lose` · counting = `ticks` · verdict = `impact` (lighter) · badges = `pop` with `every`/`until` · tap = `click`+`ding` · drama = `boom`, `explosion`, `heartbeat`, `taiko`, `sea`, `plink`.
Times are expressions: `"C:h2+0.75"`, `"SUB:x1"`, `"END:p1-0.2"`, `"TOTAL-1.5"`. Music ducks under the voice automatically.

## 7. Render → `python3 $S/render.py PROJECT "Title.mp4"`
4 parallel headless-Chrome workers → H.264 parts → concat (no re-encode) → adds mix.wav with loudnorm. ≈2 min per minute of video. Grab 4–6 frames from the MP4 with ffmpeg and look at them.

## 8. Deliver
Send the MP4 and the HTML with SendUserFile. Reply in the user's language with a few lines on what's in it: the look, the hook, how the sound works. Say plainly that the voice is synthetic and you could not listen to it, and offer to regenerate any line or switch voice. Name any placeholders (@yourhandle) and offer one next step (word-by-word subtitles, alt hook cut, another look).

## Changing a finished reel (don't redo everything)
- Wording → edit lines.json, rerun voice.py (all cues shift automatically), build, shoot, mix, render.
- Visual only → edit scene.html, build, shoot, render (mix.wav reused).
- Music/SFX only → edit audio_plan.json, run mix.py, then remux: `ffmpeg -i PROJECT/video.mp4 -i PROJECT/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5:LRA=11 -shortest out.mp4`
