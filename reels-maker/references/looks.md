# Looks — design a fresh one for every reel

Every reel gets its own visual identity chosen for **its topic and mood**. Don't reuse the previous reel's palette/fonts/motion unless the user asks for a series look.
Decide these 6 things before writing scene.html, and state them in one line to the user ("Look: warm editorial — cream, serif heads, orange accent, soft rise motion"):

1. **Mood** of the topic (urgent, calm, nostalgic, playful, serious, luxurious, techy, dramatic…)
2. **Palette**: background, ink, muted, 1–2 accents. Give accents a *meaning* (e.g. good/bad, then/now) and keep it.
3. **Type pair** (fontsource names — all verified on npm): a display face for headlines + a body face.
4. **Motion signature**: word style (`pop` bouncy, `rise` soft blur-up, `slam` punchy scale-down, `fade` calm) + scene transition (`slide`, `zoom`, `fade`, `cut`) + one recurring flourish (wipe, stamp, highlight box, camera move, glitch, underline…).
5. **Texture**: grid, grain, paper, vignette, scanlines, flat — or none.
6. **Music**: lofi / cinematic + bpm + progression (see mix.py docstring) matched to the mood.

Then check it doesn't collide with the last reel made in this conversation.

## Starting points (mix and modify — never copy one verbatim twice in a row)
| look | bg / ink / accents | fonts (head + body) | motion | texture | music |
|---|---|---|---|---|---|
| **Dark data** (EP01 example) | #0d1210 / #f2efe6 / lime #c8f55a = good, red #ff5a4e = bad | inter 800 + inter 500 | pop, slide, focus-dimming, stamps | grid + grain | lofi 96 minor_lofi |
| **Warm editorial** (starter) | #f1ece2 / #1d1b18 / #ff5b2e, #2f54ff | instrument-serif 400 + space-grotesk 500/700 | rise, zoom, highlight box | paper grain (multiply) | lofi 104 major_lofi |
| **Cinematic history** (Nusret reference) | navy→black radial / #f3ede2 / gold #e8c37a, red | playfair-display 600/800 + inter | fade captions, camera moves on SVG maps, silhouettes | grain + vignette | cinematic pads + booms |
| **Bold poster / brutalist** | #ffe14d / #111 / #111 blocks, #ff3d2e | anton or archivo-black + dm-sans | slam, cut, hard wipes, giant numbers | none (flat) | lofi 120 uplifting, punchy SFX |
| **Neon tech** | #07070c / #e8e8ff / #7cf7ff, #ff4fd8 | unbounded 700 + jetbrains-mono | rise with blur, glitch offsets (RGB split via text-shadow), scanline sweep | scanlines + glow | lofi 110 dark_minor |
| **Soft wellness** | #eef1ec / #2f3a33 / sage #8fb39a, peach #f3b49f | fraunces 600 + manrope | fade, slow zoom, organic blobs | none / soft gradient | lofi 80 major_lofi, few SFX |
| **Newspaper / explainer** | #f7f4ee / #141414 / #c8102e | libre-caslon-text 700 + ibm-plex-mono | typewriter reveal, underline draw, column layouts, stamps | paper grain | lofi 92 minor_lofi |
| **Retro 70s** | #f4e3c3 / #3b2314 / #e3672b, #f1a33a, #5c8a6b | bricolage-grotesque 800 + dm-sans | pop, rounded stripes sweeping, sunburst | grain | lofi 98 major_lofi |
| **Handmade / notebook** | #fbfaf5 / #2a2a2a / marker yellow #ffe066, blue ink #2b59c3 | caveat 700 + dm-sans | handwritten write-on (dashoffset), doodle arrows, sticky notes | lined paper | lofi 90 major_lofi |
| **Sports / hype** | #0b0b0b / #fff / #ff2d55, #00e0a4 | oswald 700 or bebas-neue + inter | slam, cut, speed lines, shake, counters | diagonal stripes | lofi 120+ dark_minor, impacts |

Font weights: display faces like anton, bebas-neue, archivo-black, dm-serif-display, instrument-serif only ship **400**. build_html.py prints a warning listing available weights if a link points to a missing one.
Non-Latin scripts / Turkish characters: fontsource packages include latin-ext; for Cyrillic/Greek/Arabic etc. pick a family that has that subset (e.g. noto-sans).

## Layout & legibility rules (all looks)
- Canvas 1080×1920. Safe zone x 60–1020, y 280–1560. Nothing important in the bottom 360 px.
- Headline 90–230 px, supporting 44–60 px; max ~6 words per on-screen line; ≥ 4.5:1 contrast.
- One idea per scene; something should move at least every ~1.5 s; hold final reveals ≥ 1 s.
- Accent color only on the 1–2 words that carry the meaning.
- Icons/illustrations: inline SVG you draw (emoji fonts don't exist in headless Chrome). No logos, characters or copyrighted art.
