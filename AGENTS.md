# Working on BIMja Video Studio

## Layout

- `src/bimja_video_studio/`: the toolkit.
  - `recipe.py` pydantic film recipe (the contract agents write). `render.py` recipe to MP4s. `graphics.py` Pillow layers for cards and annotations. `presets.py` canvases, safe areas, reframing maths, grades, transitions. `sequence.py` image sequence detection and encoding. `retime.py` frame-rate conversion. `audio.py` mix, ducking, loudness. `narration.py` voice providers. `captions.py` SRT and ASS. `qa.py` delivery checks and contact sheets. `style.py` theme, fonts, wording checks. `samples.py` synthetic footage. `cli.py` the `bvs` command. `server.py` the MCP server.
- `skills/`: agent skills. `bimja-video-studio` and `sequence-to-mp4` drive the toolkit; `bimja-reel-studio` and `openkatana-editing` came from the earlier Creative Studio plugin.
- `plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/`, `.mcp.json`: plugin entry points. Keep name, version, author and description identical across them (a test checks this).
- `examples/recipes/`: recipes that render against `samples/` (generated, not committed).
- `tests/`: `python3 -m unittest discover -v`.

## Rules

1. **No client or NDA material, ever.** No models, renders, films, stills, names or figures from client work in code, tests, docs, samples, commit messages or PR text. Use `bimja_video_studio.samples` for footage. Run `python3 scripts/check_repo_clean.py` before pushing; it reads the deny list from outside the repository.
2. **Client-facing text stays professional.** Example titles and narration are delivery-focused. The wording check in `style.py` lists banned hype words; extend it rather than weaken it.
3. **Licences.** Do not vendor GPL or LGPL code. Piper (GPL-3.0) and edge-tts (LGPL-3.0) are called as separate programs only. OpenKatana (Apache-2.0) stays a separate install behind the pinned bridge. FFmpeg is called as a process. Fonts are not bundled. Record any new dependency in `THIRD_PARTY_NOTICES.md`.
4. **No paid calls in tests or CI.** ElevenLabs and any other billed service must stay opt-in and untested in CI.
5. **FFmpeg is called with argument lists**, never a shell string. Paths from recipes resolve against the recipe folder; paths from MCP calls must stay inside `BVS_WORKSPACE`.
6. **Keep the recipe backward compatible.** New fields get defaults. `extra="forbid"` stays so typos fail loudly.
7. **Verify by rendering.** After changing the renderer, run the tests and render `examples/recipes/massing-review.json`, then look at the contact sheet and a few full frames.

## Adding an overlay type

Add the pydantic model in `recipe.py` (with a `type` literal) and include it in `Overlay`; draw it in `graphics.Painter` returning `Layer`s; map it in `Renderer.overlay_layers`; list its text fields in `on_screen_texts`; document it in `skills/bimja-video-studio/references/recipe.md`; add a test.
