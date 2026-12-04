# Cartoon Animation: young Elon Musk story (48 s, with lip sync)

| File | What it is |
|---|---|
| `elon_cartoon_animated.mp4` | **Final animated cartoon** — 48.0 s, 1920x1080 (16:9), 25 fps, 1200 hand-drawn frames, H.264 + AAC narration |
| `cartoon_render.py` | Full source of the animation engine (vector-style 2D cartoon, per-frame procedural drawing) |
| `elon_musk_childhood_story.mp4` | Earlier storyboard version (keyframes + camera moves) — kept for reference |
| `scene1.jpg` - `scene4.jpg` | AI-generated keyframes from the storyboard version |
| `narration_final_48s.wav` | 48 s voiceover (Piper TTS, en_US-ryan-high) |
| `narration.txt` | Narration script |

## What is animated
Real frame-by-frame animation (every frame drawn procedurally, no stills):
- **Lip sync** — the boy's mouth is driven by the RMS envelope of the narration audio, so his lips move exactly when (and only when) the voice speaks
- Blinking on a natural schedule, talking head-bob, breathing
- Scene 1: vintage car drives past with spinning spoked wheels, swaying jacaranda blossoms, moving sun rays
- Scene 2: drifting dust particles in sunbeams, page turn at ~7.4 s
- Scene 3: typing hands, code lines appearing on the green screen, blinking cursor
- Scene 4: boy jumping, pixel spaceship flying, twinkling starfield, floating dollar bills, parents waving in the doorway
- Cross-fade transitions between the four scenes

## Scene timeline
| Time | Scene | Narration |
|---|---|---|
| 0-12 s | Suburban street, boy narrating beside it | "Elon Musk was born in 1971 in Pretoria, South Africa." |
| 12-24 s | Reading room, book stacks, sunbeams | "As a kid, he lost himself in books." |
| 24-36 s | Desk, retro computer, green code screen | "Then he found computers and taught himself to code." |
| 36-48 s | Jump + pixel game + dollar bills + parents | Blastar line + "It was only the beginning." |
