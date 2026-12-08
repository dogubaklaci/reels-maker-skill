# 🎬 Reels Maker — a Claude skill for vertical short videos

by [Dogu Baklaci](https://github.com/dogubaklaci)

A [Claude Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) that turns a topic into a finished **Instagram Reel / TikTok / YouTube Short**:

- **1080×1920 MP4, 30 fps**, loudness-normalized to **−14 LUFS**
- **Voiceover** with offline [Piper](https://github.com/rhasspy/piper) TTS, in any language Piper has a voice for
- **Original music and sound effects**, synthesized in code (lo-fi or cinematic)
- **Animation drawn entirely in HTML/CSS/JS/SVG**, with no stock footage and no copyrighted assets
- **A new visual look for every reel**, picked to fit the topic's mood
- The **HTML animation** is delivered alongside the MP4, so you can tweak it or reuse it

The key idea is that **the animation is built after the voice**. Narration is generated first, which produces exact cue times for every line, so every word, number and card on screen lands on the syllable that says it.

```
script → lines.json → voice.py → scene.html → shoot.py → mix.py → render.py → MP4
          (lines)     (clips +    (animation   (check     (music +   (headless
                       cue times)  timed to     frames)    SFX +      Chrome →
                                   cues)                   voice)     H.264)
```

---

## Install

Copy the `reels-maker/` folder into your skills directory:

| Where | Path |
|---|---|
| Claude Code (personal) | `~/.claude/skills/reels-maker/` |
| Claude Code (project) | `.claude/skills/reels-maker/` |
| Claude.ai / Claude app | Zip the `reels-maker/` folder and upload it as a custom skill (see [Anthropic's help center](https://support.claude.com)) |

```bash
git clone https://github.com/dogubaklaci/reels-maker-skill.git
cp -r reels-maker-skill/reels-maker ~/.claude/skills/
```

Then just ask Claude:

> Make me a 45-second reel about why compound interest matters, energetic male voice, handle @myhandle

Claude writes a script (with a 0–3 s hook, two alternative hooks and a caption with hashtags), confirms it with you, picks a look and produces the video.

## Requirements

The skill runs in an environment where Claude has a shell. `scripts/setup.sh` installs most of this for you.

- **Python 3.10+** with the packages in [`requirements.txt`](requirements.txt) (`pip install -r requirements.txt`)
- **Chromium** via Playwright (headless rendering)
- **ffmpeg** (encoding and audio)
- **Node.js / npm** (fonts are fetched from `@fontsource/*` on npm at build time)
- Network access to **GitHub** (Piper voices are downloaded from the [sherpa-onnx `tts-models` release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models), since Hugging Face is often blocked in sandboxes)

```bash
bash reels-maker/scripts/setup.sh                          # deps + en_US-ryan-high + en_US-lessac-high
bash reels-maker/scripts/setup.sh tr_TR-fahrettin-medium   # add any Piper voice by name
```

Tested voices: `en_US-ryan-high` (male, energetic), `en_US-lessac-high` (female, clear), `tr_TR-fahrettin-medium`, `tr_TR-dfki-medium`, `tr_TR-fettah-medium`. Browse all voices in Piper's [VOICES.md](https://github.com/rhasspy/piper/blob/master/VOICES.md).

## Manual usage (without Claude)

Each step is a plain script, so you can drive the pipeline yourself:

```bash
S=reels-maker/scripts
P=my-reel                      # project folder: lines.json, scene.html, audio_plan.json

mkdir -p $P
cp reels-maker/assets/starter_lines.json      $P/lines.json
cp reels-maker/assets/starter.html            $P/scene.html
cp reels-maker/assets/starter_audio_plan.json $P/audio_plan.json

python3 $S/voice.py $P --voice en_US-ryan-high   # → vo/*.npy + cues.json (prints the timeline)
python3 $S/build_html.py $P "My Reel.html"       # → shareable HTML + $P/render.html (local fonts)
python3 $S/shoot.py $P 1.0,3,6,9 sheet.jpg       # contact sheet of frames to check before rendering
python3 $S/mix.py $P                             # → mix.wav (music + SFX + voice, auto-ducked)
python3 $S/render.py $P "My Reel.mp4"            # → final MP4 (≈2 min of render per minute of video)
```

### `lines.json` (one entry per spoken line)

```json
[
  {"id": "h1", "text": "You got a raise. | So why are you still broke?", "gap": 0.15, "length": 0.92},
  {"id": "x1", "text": "Then came a nicer apartment. | Plus four hundred.", "gap": 0.45}
]
```

- `gap` is the silence before the line (≈0.15 first line, 0.25–0.35 same scene, 0.6–0.75 new scene).
- `length` is Piper's `length_scale` (0.9 for a punchy hook, 1.0 normal, 1.15–1.3 dramatic).
- ` | ` splits a line and creates an exact sync point, available as `SUB(id)` in the animation.
- Write for the ear: spell out numbers, with no symbols or emoji.

### `scene.html` (the animation)

Start from `assets/starter.html`. Everything is a **pure function of time** inside `render(t)`, because the renderer seeks frame by frame. That means no CSS animations, transitions or timers. Anchor every time to a cue (`C(id)`, `END(id)`, `SUB(id,n)`, `DURATION`) and never hard-code seconds. Helpers include word-by-word text reveals (`pop`, `rise`, `slam`, `fade`), scene transitions (`slide`, `zoom`, `fade`, `cut`), easing, piecewise values and money counters.

### `audio_plan.json` (music and sound effects)

```json
{
  "style": "lofi", "bpm": 104, "progression": "major_lofi",
  "music_start": "C:p1-0.25", "music_end": "TOTAL",
  "sfx": [
    {"type": "riser",  "at": 0, "until": "SUB:h1", "gain": 0.12},
    {"type": "impact", "at": "SUB:h1+0.05", "gain": 0.7},
    {"type": "whoosh", "at": "C:p1-0.25"}
  ]
}
```

Styles are `lofi` (presets: `minor_lofi`, `major_lofi`, `dark_minor`, `uplifting`), `cinematic` (pad chords you place yourself) and `none`. SFX types are `whoosh riser impact boom explosion glide ticks ding lose pop click heartbeat taiko plink sea`. The full schema is in the docstring at the top of `scripts/mix.py`.

## Repository layout

```
reels-maker/
├── SKILL.md                     # instructions Claude follows
├── scripts/
│   ├── setup.sh                 # deps + Piper voices
│   ├── voice.py                 # lines.json → voice clips + cues.json
│   ├── build_html.py            # scene.html → shareable HTML + render.html
│   ├── shoot.py                 # contact sheet of frames for checking
│   ├── mix.py                   # synthesized music + SFX + voice → mix.wav
│   └── render.py                # parallel headless-Chrome render → MP4
├── assets/
│   ├── starter.html             # engine + themeable starter scenes
│   ├── starter_lines.json
│   └── starter_audio_plan.json
├── references/
│   └── looks.md                 # 10 visual "looks" (palette, fonts, motion, texture, music)
└── examples/
    ├── ep01-why-youre-always-broke/   # complete 63 s explainer
    └── reference-cinematic-nusret.html # cinematic history-story reference
```

## Notes and limits

- The voice is synthetic. Claude can't listen to the result, so give the audio a listen before you post.
- Facts and statistics in a script should be verified; the skill asks Claude to search or mark them as illustrative.
- Rendering is CPU-bound: about 2 minutes per minute of video with 4 workers.

## License

The code and templates in this repository are released under the [MIT](LICENSE) license.

This repository does **not** include or redistribute any third-party software or voice models. `setup.sh` downloads them on your machine, and each comes under its own license:

| Component | License | What it means for you |
|---|---|---|
| [Piper TTS](https://github.com/OHF-Voice/piper1-gpl) (`piper-tts` on PyPI) | GPL-3.0 (since 2025; the archived `rhasspy/piper` was MIT) | Fine to install and use. If you redistribute Piper itself, GPL terms apply. |
| Piper **voice models** | Varies by voice (the dataset the voice was trained on) | Read each voice's `MODEL_CARD` before using it in monetized or commercial videos. |
| `en_US-ryan-high` (a default voice) | Trained on RyanSpeech, **CC BY-NC-SA 4.0** | **Non-commercial only.** |
| `en_US-lessac-high` (a default voice) | Trained on Blizzard 2013 Lessac data, under its own license | Check the dataset license before commercial use. |
| Playwright / Chromium | Apache-2.0 / BSD | Permissive. |
| ffmpeg | LGPL / GPL | Used as an external tool. |
| Fonts from `@fontsource` | Mostly SIL Open Font License | Free to use in videos. |

**If you plan to monetize your reels**, pick a voice whose dataset license allows commercial use (check the model card) and pass it with `--voice`.

## Author

Created by **Dogu Baklaci** ([@dogubaklaci](https://github.com/dogubaklaci)). Issues and pull requests are welcome.
