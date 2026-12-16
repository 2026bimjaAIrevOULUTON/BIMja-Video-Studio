# BIMja Video Studio

Turn a recorded BIM demonstration or a verified PNG sequence into a reviewable MP4. This repository carries **BIMja Creative Studio 0.1.1**, its two agent workflows and a standalone FFmpeg finishing command.

| Task | Entry point | What runs locally |
| --- | --- | --- |
| Plan reels, walkthroughs, 3D lessons, client films, music-only cuts or animated episodes | [BIMja Reel Studio](skills/bimja-reel-studio/SKILL.md) | Production guidance for a compatible agent host, including narration, shot records and privacy review |
| Check canonical frames | [Manifest verifier](skills/bimja-reel-studio/scripts/verify_render_manifest.py) | Python checks frame order, paths, hashes, dimensions, PNG structure and timing |
| Trim, fit, caption and mix a delivery | [FFmpeg finishing](skills/bimja-reel-studio/references/ffmpeg-finishing.md) | Local movie or manifest in, H.264 MP4, contact sheet and measured output report out |
| Edit timelines, build compositions, process 3D scenes and render | [OpenKatana editing](skills/openkatana-editing/SKILL.md) | A bridge to the separately installed engine, with [75 operation signatures](skills/openkatana-editing/references/catalog.json) |

## Try a local export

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

## Use the plugin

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

Tests cover plugin resources, manifest validation, mocked dispatch of every catalog entry and real FFmpeg exports with synthetic media. Media tests skip if FFmpeg or ffprobe is absent. Install Pillow to run pixel decoding checks. The suite needs no network, paid accounts, production media or upstream engine.

Keep projects, source footage and render jobs outside version control. The repository includes public reference links and editorial observations. It grants no rights to third-party media. Preserve the [upstream notices](skills/openkatana-editing/references/engine-workflow.md) when distributing external dependencies.

For an opt-in integration check, run `"$PYTHON" tests/check_engine.py --engine "$ENGINE"` in the engine environment with Chrome, FFmpeg and ffprobe available. This compares live operation names, runs the synthetic trim and HDR preview, then renders a title and a six-frame WebGL sequence through the bridge. Temporary projects are discarded. The separate integration job uses a pinned checkout without demo media or model weights and never connects to a model service.
