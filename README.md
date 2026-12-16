# BIMja Video Studio

Turn BIM renders into finished films. Point an agent at a folder of Navisworks frames and ask for a titled, annotated, narrated film in 16:9 and 9:16; the toolkit does the frame work with FFmpeg and checks the delivery. This repository carries **BIMja Creative Studio 0.2.0**: the Video Studio toolkit with its MCP server and command line, two new agent skills, and the earlier Reel Studio and OpenKatana workflows.

> The repository is private. Its owner can change that in the GitHub settings.

| Task | Entry point | What runs locally |
| --- | --- | --- |
| Compose a film: opener, title cards, lower thirds, callouts, highlights, dimension lines, transitions, grade, music, narration, captions, 16:9 / 9:16 / 4:5 | [Video Studio skill](skills/bimja-video-studio/SKILL.md) | `bvs render` or the `render_film` MCP tool: JSON recipe in, MP4s, SRT, contact sheet and report out |
| Image sequence to MP4, and low frame rate (for example 6 fps) to 24 fps by interpolation, blending or repeat | [Sequence to MP4 skill](skills/sequence-to-mp4/SKILL.md) | `bvs inspect`, `bvs retime`, `bvs encode` or the matching MCP tools |
| Plan reels, walkthroughs, 3D lessons, client films, music-only cuts or animated episodes | [BIMja Reel Studio](skills/bimja-reel-studio/SKILL.md) | Production guidance for a compatible agent host, including narration, shot records and privacy review |
| Check canonical frames | [Manifest verifier](skills/bimja-reel-studio/scripts/verify_render_manifest.py) | Python checks frame order, paths, hashes, dimensions, PNG structure and timing |
| Trim, fit, caption and mix a single delivery | [FFmpeg finishing](skills/bimja-reel-studio/references/ffmpeg-finishing.md) | Local movie or manifest in, H.264 MP4, contact sheet and measured output report out |
| Edit timelines, build compositions, process 3D scenes and render | [OpenKatana editing](skills/openkatana-editing/SKILL.md) | A bridge to the separately installed engine, with [75 operation signatures](skills/openkatana-editing/references/catalog.json) |

## Quick start: Video Studio

Needs Python 3.10+, FFmpeg 6+ with ffprobe, libx264, AAC and libass, and ideally the Inter font. From the repository root:

```bash
pip install .            # or: uv tool install .
bvs capabilities         # presets, grades, transitions, installed voices

# Synthetic test footage (an orbit around an abstract massing; no client data)
bvs sample samples/orbit --frames 48
python3 -c "from bimja_video_studio import samples; samples.make_still('samples/still.png')"
bvs tone-bed samples/bed.wav --seconds 40

# Smooth a 6 fps render to 24 fps, or compare all three modes
bvs retime samples/orbit samples/orbit_24.mp4 --from 6 --to 24
bvs retime samples/orbit samples/compare --from 6 --to 24 --compare

# Render the example film in 16:9 and 9:16
bvs validate examples/recipes/massing-review.json
bvs render examples/recipes/massing-review.json --out samples/renders
```

The render writes `massing_review_16x9.mp4`, `massing_review_9x16.mp4`, an SRT and a contact sheet for each, and `massing_review_report.json` with the segment ledger, narration timing, loudness and delivery checks. See the [recipe guide](skills/bimja-video-studio/references/recipe.md) for every field.

![Contact sheet of the 16:9 example](docs/samples/massing_review_16x9_contact.png)

**Frame rate.** Interpolation is the default for low-frame-rate footage. It can warp thin parts (railings, mullions, cables, grid lines) and fast camera turns; when a shot does, set `"retime": "blend"` or `"repeat"` on that segment. RIFE AI interpolation is used only if `rife-ncnn-vulkan` is installed and you pass `--engine rife`.

**Narration.** Draft with the free `placeholder` voice (timed silence that drives captions). For client films the free default is Piper with the `en_US-ljspeech-high` voice, which runs offline and was trained on public-domain recordings: `pip install piper-tts`, `bvs voices download`, then render `examples/recipes/massing-review-voiced.json`. Voices whose terms forbid commercial use stop a client render. edge-tts is for internal drafts only, and ElevenLabs bills the account it runs on. See [narration and captions](skills/bimja-video-studio/references/narration.md).

**Protected terms.** Keep client names and NDA project codes in `~/.bvs-denylist` (one per line, never committed). The wording check reads it, and `python3 scripts/check_repo_clean.py` fails if any file in the repository mentions one.

## Use it from an agent

- **Claude Code:** add the repository as a plugin marketplace (`/plugin marketplace add PATH_OR_REPO`) and install `bimja-creative-studio`. [.claude-plugin/plugin.json](.claude-plugin/plugin.json) loads the skills, and [.mcp.json](.mcp.json) starts the MCP server with `uv run --project ${CLAUDE_PLUGIN_ROOT} bvs-mcp`. Without uv, change the command to `bvs-mcp` after `pip install .`.
- **Claude Desktop or any MCP client:** run `bvs-mcp` (stdio). Set `BVS_WORKSPACE` to the folder holding your renders; every path the tools touch must be inside it.
- **Codex and other hosts:** [plugin.json](plugin.json) and [.codex-plugin/plugin.json](.codex-plugin/plugin.json) point at the `skills/` folder.

MCP tools: `studio_capabilities`, `inspect_sequence`, `sequence_to_mp4`, `retime_sequence`, `recipe_schema`, `validate_recipe`, `render_film`, `check_video`, `contact_sheet`, `make_sample_sequence`, `lint_text`, `list_voices`, `download_voice`.

Agents working on this repository should read [AGENTS.md](AGENTS.md).

## Finish a single movie with the Reel Studio helper

Use Python 3.11+ and FFmpeg with ffprobe, libx264, AAC and libass. Pillow adds pixel decoding to the verifier. From the repository root, run this example in a fresh directory for outputs.

```bash
REEL=skills/bimja-reel-studio/scripts
mkdir -p jobs
ffmpeg -v error -n -f lavfi -i testsrc2=size=640x360:rate=24 -t 3 \
  -c:v libx264 -pix_fmt yuv420p jobs/source.mp4
python3 "$REEL/finish.py" jobs/source.mp4 --out jobs/review \
  --start 0.5 --duration 2 --size 360x640
```

The example produces 48 silent frames. Inspect [the finishing options](skills/bimja-reel-studio/references/ffmpeg-finishing.md) before using real media.

- `jobs/review/film.mp4` contains the fitted picture. Source audio is omitted by default. Use `--keep-audio` only for approved source sound or `--audio /path/to/mix.wav` for a replacement mix.
- `jobs/review/contact.png` samples the encoded film. Review the full cut for privacy, technical accuracy, caption timing and legibility.
- `jobs/review/verification.json` records the delivery SHA-256, frame count, rate, dimensions, duration and audio presence. Audio exports include integrated loudness and true peak measured after AAC encoding.

Supply output-relative SRT cues with `--captions`. Use `--lufs` for optional single-pass normalization. The helper accepts square-pixel SDR material. Handle HDR and wide gamut with a deliberate color-managed workflow. Each run needs a new output directory. A failed run can leave partial files without a verification report.

## Export canonical frames

```bash
REEL=skills/bimja-reel-studio/scripts
python3 "$REEL/verify_render_manifest.py" /path/to/render-manifest.json
python3 "$REEL/finish.py" /path/to/render-manifest.json --out jobs/model-review
```

Follow the [manifest contract](skills/bimja-reel-studio/references/render-contracts.md). The exporter checks the complete sequence before encoding, respects recorded order and rational frame rate, and leaves the original frames in place. It stages temporary links or copies, so allow space for a second sequence across filesystems. Verification covers the supplied records and files. Keep evidence of the source revision, actual renderer and approved finishes separately.

## Reel Studio plugin notes

Point a compatible host at the repository root with [plugin.json](plugin.json) or [.codex-plugin/plugin.json](.codex-plugin/plugin.json). Keep the entire `skills/` directory alongside them. A host that loads skills directly can use each directory under `skills/`. The Python commands also work independently.

For example, ask the agent to turn approved footage into a 30-second vertical lesson, preserve the full toolbar at the start of each action, replace classroom sound with supplied narration, and provide a shot ledger and captions. See the [creative guide](skills/bimja-reel-studio/references/creative-production.md) and [reference-led lesson guide](skills/bimja-reel-studio/references/reference-led-reels.md).

[Live capture](skills/bimja-reel-studio/references/live-rendering.md), [material fidelity](skills/bimja-reel-studio/references/material-fidelity.md), [offline rendering](skills/bimja-reel-studio/references/offline-rendering.md) and [release checks](skills/bimja-reel-studio/references/validation-and-engineering.md) describe workflows to apply on an equipped host. The [coverage table](skills/bimja-reel-studio/references/report-coverage.md) separates proposed platform changes from available helpers. This plugin ships no BIM viewer, voice model, hosted service or Blender installation.

## Connect OpenKatana

Use a trusted clean checkout of [OpenKatana 0.1.3](https://github.com/rk0neki/OpenKatana/tree/b9282bf0740a7df5b5a8862b5e289ef4cd642641) at the exact [locked revision](skills/openkatana-editing/references/engine-lock.json). Follow the [engine workflow](skills/openkatana-editing/references/engine-workflow.md) and upstream setup in an isolated environment. Keep projects outside the checkout. The bridge checks the commit and tracked changes, then invokes the engine CLI. It provides no sandbox for third-party code.

```bash
ENGINE=/absolute/path/to/OpenKatana
PYTHON=/absolute/path/to/engine-venv/bin/python
WORKSPACE=/absolute/path/to/projects
KATANA=skills/openkatana-editing/scripts
BRIDGE="$KATANA/openkatana_bridge.py"
"$PYTHON" "$BRIDGE" --engine "$ENGINE" --workspace "$WORKSPACE" catalog
"$PYTHON" "$BRIDGE" --engine "$ENGINE" --workspace "$WORKSPACE" doctor
"$PYTHON" "$KATANA/probe_runtime.py" --engine "$ENGINE"
"$PYTHON" "$KATANA/smoke_ffmpeg.py" --engine "$ENGINE" --out jobs/engine-smoke
```

Use `call TOOL --arguments /absolute/path/to/args.json` in place of `catalog` with an object matching the live signature. The browser probe launches Chromium. The separate synthetic FFmpeg smoke test exercises a non-browser export. Check optional Studio, MCP, Blender, ComfyUI and transcription dependencies per job. The catalog alone cannot establish runtime readiness.

## Run the checks

```bash
python3 -m unittest discover -v
```

Tests cover plugin resources, manifest validation, mocked dispatch of every catalog entry and real FFmpeg exports with synthetic media. The Video Studio tests (recipe model, wording checks, sequence detection, all three frame-rate modes, a full two-preset render and the MCP workspace guard) run when the toolkit is installed (`pip install .`) and skip otherwise. Media tests skip if FFmpeg or ffprobe is absent. Install Pillow to run pixel decoding checks. The suite needs no network, paid accounts, production media or upstream engine.

Keep projects, source footage and render jobs outside version control. The repository includes public reference links and editorial observations. It grants no rights to third-party media. Preserve the [upstream notices](skills/openkatana-editing/references/engine-workflow.md) when distributing external dependencies.

For an opt-in integration check, run `"$PYTHON" tests/check_engine.py --engine "$ENGINE"` in the engine environment with Chrome, FFmpeg and ffprobe available. This compares live operation names, runs the synthetic trim and HDR preview, then renders a title and a six-frame WebGL sequence through the bridge. Temporary projects are discarded. The separate integration job uses a pinned checkout without demo media or model weights and never connects to a model service.
