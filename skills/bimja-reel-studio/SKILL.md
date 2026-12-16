---
name: bimja-reel-studio
description: Produce and verify BIMja reels, model walkthroughs, client films and animated episodes with traceable footage, material fidelity and reproducible frame exports. Use for BIMja video production, live model capture, optional quality or offline rendering, and related rendering workflow updates.
---

# BIMja Reel Studio

Create the requested finished film from an evidenced source model or an explicitly illustrative scene. Preserve the established reel, client-film, music-only and animated-episode workflows. Follow the user's format, duration, narrator and brand choices.

## Choose the route

Read only the references needed for the current job:

| Work | Reference |
| --- | --- |
| Browser-independent trims, reframing, captions, audio levels and finishing QA | [FFmpeg finishing](references/ffmpeg-finishing.md) |
| Reference-led 30/60-second tutorials, 3D explanation and privacy-safe classroom edits | [Reference-led reels](references/reference-led-reels.md) |
| Reels, storyboarding, narration, brand, client films, music-only cuts and episodes | [Creative production](references/creative-production.md) |
| Actual BIMja footage, command discovery, WebGL reference and optional WebGPU | [Live rendering](references/live-rendering.md) |
| Surface finishes, IFC/Revit/glTF UVs, protected materials, texture privacy | [Material fidelity and assets](references/material-fidelity.md) |
| Immutable snapshots, render jobs and canonical output evidence | [Contracts and manifests](references/render-contracts.md) |
| Optional local Blender/Cycles and denoising | [Offline rendering](references/offline-rendering.md) |
| Film verification or explicitly requested platform engineering, CI and benchmarks | [Validation and engineering](references/validation-and-engineering.md) |
| Audit against the supplied 5 December 2026 report | [Report coverage](references/report-coverage.md) |

These references set production requirements. They do not install renderers or prove that BIMja implements the proposed APIs. Check the running build and its tests before describing a capability as available. A skill update does not complete the platform backlog.

## Learn the requested visual language

When supplied reference reels, study their presentation and learning flow rather than turning the task into an account-performance audit. Read [Reference-led reels](references/reference-led-reels.md). Separate observed frames, heard audio and the user’s stated preferences; preserve gaps honestly. Use [Reference inventory](references/reference-inventory.json) for the current selection. Build original scenes and narration, not copies of creators’ assets or identities.

## Begin with source and capability evidence

1. Resolve the requested project, model/drawing revision, audience, aspect ratio, duration and accepted voice. Reuse choices already made. Keep drawing issue status separate from model exchange version.
2. Inspect the current tools, files and application capabilities. Discover BIMja commands and signatures from the active host/registry; do not assume a remembered command count, executable, browser flag, API, network route or GPU exists.
3. Record what the scene actually represents. Use the source model's stable IDs and command log for real work. Link every technical claim to a model, drawing or authoritative source. Label simulations, reconstructed context, sample costs and demonstration programmes.
4. Choose a supported capture route. Keep the existing WebGL viewer as the BIM interaction reference. Use WebGPU only after explicit opt-in and a successful capability/self-test. Use Blender only when the local adapter, executable and exchange route have been verified.
5. If a requested quality engine is unavailable, finish the useful supported work and state the specific limitation. Do not invent a command, substitute artwork as platform footage, or modify the application merely to finish an ordinary film request.

## Keep model truth intact

- Distinguish **live BIMja capture**, **BIMja data rendered by an external adapter**, and **illustrative animation** in the shot ledger and delivery notes. Name the renderer actually used. A generated image, standalone Three.js scene or Blender render is not evidence of a live BIMja viewport.
- Preserve engineering materials, source identifiers, quantities, geometry, classifications and ratings. Agents propose appearance changes; they do not approve their own proposals or bypass approval through headless, runner, script or auto-apply paths. The material domain must enforce this restriction. If it does not, record a suggestion without applying it.
- Retain explicit IFC/glTF UVs and per-face bindings. Mark generated UVs as derived and missing textures as missing. Do not promise lossless Revit-to-IFC appearance from a successful geometry import.
- Resolve render assets from a local content-addressed manifest. Do not follow external texture/HDR/font URLs implicitly. A user-approved acquisition is a separate operation with origin, bytes, licence and a local hash.
- Use first-class, discovered BIMja commands. Direct `window.__bimjaViewer` access and renderer/material injection are unsupported, unversioned debug techniques, excluded from routine footage and from evidence of supported capabilities. See the located legacy recipe in the live-rendering reference.
- A successful image does not establish coordinated geometry, GFC readiness, cost certification, LOD 500 or a live digital twin. Report only the evidence actually obtained.

## Produce the film

Write a shot ledger linking each shot to source revision, stable IDs, visible action, camera and narration. Keep separate `spoken` and `caption` strings. Generate or obtain speech before locking shot lengths; preserve names, numbers, negations and units. Use the selected narrator, including an accepted soft female voice; do not impose the old male-only preset.

For standalone graphics, drive animation from frame index/timeline time with a seeded `setTime(t)` function. For actual model finals, freeze each frame's snapshot, complete its render, save it and only then advance the timeline. Do not drive progressive accumulation from a moving wall-clock scene.

Retain the canonical PNG frame sequence and `render-manifest.json`, with input hashes, renderer/dependency versions, seed, dimensions, sample settings and frame hashes. A manifest built after an ordinary recording is useful metadata but does not retroactively prove deterministic capture. MP4/WebM are delivery derivatives: probe the exact browser encoder configuration or installed local encoders first, and keep frames if encoding fails. Intermediate-frame blending is a labelled preview effect, never a substitute for canonical final frames.

Use fresh job directories and measured resource limits. Preserve partial results and a resumable ledger. Keep user updates responsive while long renders run; do not end a turn claiming an unfinished background render is delivered.

## Verify and deliver

- Inspect representative stills before rendering and a contact sheet extracted from the encoded film afterwards, including every important action and edit seam.
- Check geometry/UV/finish orientation, stable-ID callouts, label collisions, reading time, safe areas, blank frames and capture errors. Verify narration by playback or transcription as available; ASR similarity alone does not validate dimensions or technical claims.
- Check actual frame count, dimensions, frame rate, audio presence, duration, dialogue loudness and peaks. Derive frame count from the requested duration; 1,800 frames applies only to a 60-second, 30-fps job.
- Run `python3 <skill-dir>/scripts/verify_render_manifest.py <job-dir>/render-manifest.json` when a canonical sequence exists. This helper checks manifest/file integrity; it does not render, prove model provenance, inspect appearance or certify GPU determinism. Read its warnings as well as its exit status.
- Deliver the film, retained evidence and requested editable sources through the available file workflow. State the actual engine/source, checks performed, illustrative content and any remaining limitation. Never report an unrun check as passed.

Creating a film does not authorize public posting, scheduling, external model upload, live-platform deployment or protected design changes. Continue all work already authorized by the user; seek further authorization only for an action outside that scope.
