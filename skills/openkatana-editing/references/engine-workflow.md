# Engine workflow and verified scope

Pinned source: https://github.com/rk0neki/OpenKatana at b9282bf0740a7df5b5a8862b5e289ef4cd642641 (version 0.1.3), inspected 6 December 2026.

Use the full pinned source as a separate dependency. Inspect its pyproject and lockfile; create an isolated Python environment using the upstream supported setup. Retain upstream LICENSE, NOTICE, THIRD_PARTY_NOTICES.md, earlier MIT notice and all bundled font/library notices. The engine uses Apache-2.0; external binaries, model weights and footage have separate rights. The original BIMja bridge does not replace or relicense upstream.

Observed source capabilities: project/timeline editing and revision history; reference analysis/shot sheets; captions/transcription/audio analysis and score synthesis; compositions/text/effects; 3D scene/model import and optional Blender; render/review; Studio and MCP; Comfy workflows/model adapters; separate HDR processing. The live catalog enumerated 75 operations. This is a source/catalog inventory, not verification of every operation.

At package build: CLI catalog and doctor executed; 19 upstream contract/API/JSON-operation tests and 5 bridge tests passed; bridge catalog and create_project executed. A real render attempt was blocked: a Chromium wrapper existed but its executable was missing, and browser download returned HTTP403. A separate real FFmpeg/HDR finishing fixture passed: create project, import/trim, PNG overlay, fades, 24 frames at 320×180/24fps, one-second SDR preview export. No Canvas/3D render parity, Studio UI, MCP endpoint, Comfy service, Blender job or model workflow was verified. Re-test on the actual production host; do not carry the historical blocker forward as an assumed permanent environment limitation.

Use source media with traceable permissions. Import actual BIMja renders or model exports via supported engine operations. Direct BIMja/Revit live synchronization is not implemented by this bridge. Generated illustrative animation is not captured platform footage. Do not discard original material or private editing logs when making public code releases.

Run the bundled smoke_ffmpeg.py with the engine environment’s Python, --engine pointing to the pinned checkout and --out a new directory. It generates a synthetic fixture, uses the real bridge, checks the exported MP4 and writes receipts. This tests only the stated non-browser path. Run test_bridge.py for adapter rejection/argument handling checks.
