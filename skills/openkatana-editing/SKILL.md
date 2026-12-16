---
name: openkatana-editing
description: Edit BIMja videos with a separately installed pinned OpenKatana engine using its complete CLI tool catalog. Use for timeline editing, captions, composition, 3D and export workflows when a local engine is available.
---

# OpenKatana editing for BIMja

Use the complete upstream engine at the revision in [engine-lock.json](references/engine-lock.json). Do not claim that this skills-only plugin installs binaries, hosts an MCP endpoint or supplies ComfyUI/model services. Read [engine workflow](references/engine-workflow.md) before setup or production.

## Discover and execute

1. Resolve an authorized media source, a new project workspace and an equipped local execution environment. Keep project workspaces outside the engine checkout and never overwrite originals.
2. Inspect the installed engine revision, dependency environment and available tools. Use the bundled bridge with explicit engine/Python/workspace paths. Its catalog action passes through all engine operations; [catalog.json](references/catalog.json) is a pinned evidence snapshot, not a live connection.
3. Run doctor, then `python scripts/probe_runtime.py --engine ENGINE` with the engine environment’s Python to actually launch Chromium; export a small fixture. A doctor result that finds a wrapper path is not proof the browser launches. Verify FFmpeg, font readiness, decode, dimensions and audio. Test Studio/MCP/Comfy/Blender only when required and available.
4. Build the edit in its own project. Import authorized footage, create the timeline, add original explanatory graphics, measured narration timings and captions, preview, then export. Use current tool signatures and revision guards; do not invent arguments or bypass stale-write checks.
5. Preserve media hashes, upstream revision, source timecodes, edit decisions and actual test results. Run the BIMja Reel Studio quality/privacy checks for the final encoded file.

## Bridge commands

Use actual absolute paths in place of ENGINE, PYTHON and WORKSPACE; no shell interpolation of external values:

```text
python scripts/openkatana_bridge.py --engine ENGINE --python PYTHON --workspace WORKSPACE catalog
python scripts/openkatana_bridge.py --engine ENGINE --python PYTHON --workspace WORKSPACE doctor
python scripts/openkatana_bridge.py --engine ENGINE --python PYTHON --workspace WORKSPACE call TOOL --arguments ARGUMENTS_JSON_FILE
```

The bridge checks the exact upstream commit and tracked changes, validates the argument JSON is an object, and invokes the upstream CLI unchanged. Upstream dispatch validates the tool name. It does not sandbox upstream tools or make arbitrary third-party workflows safe. Inspect external scripts/workflows before execution. Do not submit private material to hosted services or download models without authorization. Keep all 75 operations available through the pinned engine rather than rewriting a limited subset and claiming parity.

Run `python scripts/test_bridge.py` for adapter checks. Run `python scripts/smoke_ffmpeg.py --engine ENGINE --out NEW_DIRECTORY` with the engine environment’s Python for an actual non-browser export fixture.

Separate source preservation, adapter execution and operational parity. Report each required feature as observed, tested, blocked or not run. No posting or scheduling without approval for the final output.
