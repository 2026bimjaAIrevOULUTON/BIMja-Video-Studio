---
name: bimja-video-studio
description: Compose finished films from BIM renders with the BIMja Video Studio toolkit. Turns Navisworks or other image sequences, clips and stills into MP4s with openers, title and end cards, lower thirds, callouts, highlights, dimension lines, transitions, grades, a music bed, narration, burned and sidecar captions, and 16:9, 9:16 and 4:5 exports. Use when a user asks to edit, annotate, title, narrate, caption or export a model film or walkthrough.
---

# BIMja Video Studio

Write a film **recipe** (JSON), validate it, render it, check it, and show the user the result. The renderer does the frame-level work with FFmpeg; your job is the edit: what to show, in what order, with which words.

## Tools

Use the `bimja-video-studio` MCP server when it is connected. Otherwise run the command line from an install of this repository (`bvs ...`, or `python -m bimja_video_studio.cli ...` with `src` on `PYTHONPATH`).

| Step | MCP tool | Command |
| --- | --- | --- |
| See presets, grades, transitions, voices | `studio_capabilities` | `bvs capabilities` |
| Describe a render folder | `inspect_sequence` | `bvs inspect FOLDER` |
| Low frame rate to 24 fps | `retime_sequence` | `bvs retime FOLDER out.mp4 --from 6 --to 24` |
| Recipe format | `recipe_schema` | `bvs schema` |
| Check a recipe and its wording | `validate_recipe` | `bvs validate film.json` |
| Render all presets | `render_film` | `bvs render film.json --out renders` |
| Delivery checks | `check_video` | `bvs check film.mp4 --duration 42` |
| Review stills | `contact_sheet` | `bvs contact film.mp4 sheet.png` |
| Test footage with no client data | `make_sample_sequence` | `bvs sample samples/orbit` |

## Workflow

1. **Collect the brief.** Audience (`internal`, `client`, `public`), formats (16:9, 9:16, 4:5), length, the story in three to six beats, the words for titles and narration, and the voice. Reuse what the user already decided.
2. **Inspect the footage.** Run `inspect_sequence` on every render folder. Note frame count, size, missing frames and the frame rate the frames were rendered for. If it is below the film rate (for example 6 fps Navisworks output), set `retime` on that segment or prepare it with the [sequence-to-mp4 skill](../sequence-to-mp4/SKILL.md).
3. **Write the recipe.** Follow [the recipe guide](references/recipe.md). Place callouts and highlights in source coordinates (0 to 1 across the render) so they stay on the object in every aspect ratio.
4. **Validate.** Fix every `error` finding. Hype words fail client and public films; keep wording plain and delivery-focused ([style guide](references/style.md)).
5. **Render** to a fresh output folder. Read `warnings` in the result: placeholder narration, narration that overlaps or overruns, retimed footage, missing frames.
6. **Review.** Open the contact sheet, then spot-check full frames where callouts and captions sit. Run `check_video` if you changed anything by hand.
7. **Report** the files, durations, what each preset is for, and anything the user still has to decide (voice, licensed music, final wording).

## Narration and voice

Read [narration and captions](references/narration.md) before adding a voice. In short: draft with the free `placeholder` provider (timed silence, so captions and pacing are right), then use a recorded file or `piper` with the default voice `en_US-ljspeech-high` (free, offline, public-domain recordings) for anything a client sees. `edge-tts` is for internal drafts only. **ElevenLabs spends the user's credits; use it only after the user says yes to that render.**

## Rules that always apply

- Use the user's own approved footage, or synthetic samples. Never put client models, renders, names or figures into a public film, a repository or a shared sample. Keep a deny list of protected terms outside the repository (`.bvs-denylist` or `BVS_DENYLIST`); the wording checks read it.
- Keep client-facing text professional. No "shock", "reveal", "insane" and similar.
- The music bed from `bvs tone-bed` is a synthetic draft bed. Use a licensed track for delivery.
- Do not claim the film shows something the model does not. Label illustrative or simulated content.
- For compositing beyond this toolkit (3D scenes, HTML compositions, effects stacks), use the [OpenKatana editing skill](../openkatana-editing/SKILL.md); for production planning and capture rules, use [BIMja Reel Studio](../bimja-reel-studio/SKILL.md).
