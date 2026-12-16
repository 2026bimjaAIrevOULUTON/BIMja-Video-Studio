# Coverage of the supplied rendering engineering report

## Interpretation

Source: the user's **BIMja Live Rendering, Material Fidelity and Offline Render Engineering Report**, supplied on 5 December 2026, plus the uploaded older `bimja-reel-studio.skill` and the installed Reel Studio/BIMja instructions inspected during this update. The report's prior-chat citation IDs are not reusable evidence of fresh verification. Use the actual source and execution records for current claims.

The installed Reel Studio skill now covers every backlog item below as a production rule, engineering requirement or conditional workflow. This is **skill coverage**, not a report that all platform features are implemented. No current BIMja-platform HEAD, renderer implementation, device matrix or project federation was certified by this skill update. The added frame-evidence helper is executable; it does not implement a renderer, importer, approval gate or Blender adapter.

| Report ID | Coverage in this skill | Evidence still required to close the platform item |
| --- | --- | --- |
| RND-000 | [Validation and engineering](validation-and-engineering.md): fresh fetch, verified base, ancestry and generated provenance. | Actual platform branch/CI artifact with current base and build SHAs. |
| RND-001 | Validation and engineering: preserve 614400-byte initial gzip gate; raw/Brotli/top contributors and separate lazy budget. | Built graph and measured passing budget reports. |
| RND-002 | [Contracts](render-contracts.md) and [live rendering](live-rendering.md): semantic snapshot above adapters, current WebGL retained. | Implemented adapter and passing original interaction regressions. |
| RND-003 | Live rendering: opt-in flags, adapter/device/limits/init/smoke probe and kill switch. | Actual supported/unsupported capability and fallback tests. |
| MAT-001 | [Material fidelity](material-fidelity.md) and contracts: separate engineering identity, appearance and per-face provenance. | Native serialization/save/load and adapter fidelity tests. |
| MAT-002 | Material fidelity: inspect current web-ifc extraction; preserve indexed UVs/seams and report unsupported mappings. | Implemented importer with actual entity/coordinate evidence. |
| MAT-003 | Material fidelity: all seven IFC/Revit/glTF/semantic fixture categories with topology/appearance distinction. | Committed fixtures, genuine Revit export and passing numeric/visual checks. |
| AGT-001 | Material fidelity: proposals across all modes, authenticated human approval, immutable protected fields and durable audit. | Domain/command-bus enforcement and adversarial route tests. Skill instructions alone cannot close this. |
| RND-101 | Live rendering: lazy optional WebGPU raster, reference WebGL fallback and conditional device lanes. | Implemented adapter, initial-graph isolation and real-device smoke evidence. |
| RND-102 | Live rendering: experimental static scene first; pin compatible Three/path-tracer/BVH triplet. | Installed exact dependencies and passing path render/capability tests. |
| RND-103 | Live rendering: resource ledger, dedupe, texture/resolution/sample profiles and workload rejection. | Measured limits/allocations and oversized-scene behavior. |
| RND-104 | Live rendering and validation: loss/OOM supervision with semantic state and camera recovery. | Forced failure tests on actual implementations/devices. |
| RND-105 | Contracts and live rendering: independently frozen frames, input hashes/settings/seeds and resumable jobs. | Working snapshot/job runner and repeatability evidence. Helper checks only recorded outputs. |
| RND-106 | Contracts: retained PNG sequence, manifest verification and capability-driven encoder/muxer route. | Actual export pipeline, supported configurations and encoder-failure preservation test. |
| AST-001 | Material fidelity: content-addressed local assets, explicit acquisition, sanitization and loader privacy. | Store/importer implementation and observed network/security tests. |
| RND-107 | Validation: picking, isolate, clipping, BCF, walkthrough, federation, stable IDs and save/load references. | Executed regression suite on the actual reference viewer. |
| PERF-001 | Validation: versioned benchmark manifest, five runs, metrics and declared regression tolerance. | Recorded measurements/raw artifacts from the fixed runner. |
| DOC-001 | Validation and creative guidance: no unmeasured vendor parity or historical runtime claims. | Review of public platform/marketing copy against actual benchmark evidence. |
| LIC-001 | Validation and offline rendering: authoritative repository licence, SBOM and distribution terms. | Current repository wording/dependency review and any required legal decision. |
| DEN-001 | Offline rendering: optional browser OIDN study with exact size/version/licence/device measurements. | Selected browser implementation and evaluation results; no pack bundled here. |
| BLD-001 | [Offline rendering](offline-rendering.md): external executable/version/engine/device and smoke probe. | Actual installed-version compatibility matrix. |
| BLD-002 | Offline rendering and contracts: local exchange/sidecar, fixed Cycles settings, frame hashes and input-level reproducibility. | Implemented adapter and reproducible headless render/interchange tests. |
| BLD-003 | Offline rendering: external-install-first, separate binary/add-on distribution and licence gate. | Packaging decision and applicable notices/source obligations before distribution. |
| DOC-002 | Validation: generate docs/counts from the actual registry, check drift in CI. | Platform generator/CI output; no hard-coded count introduced into this skill. |
| DOC-003 | Live rendering: exact installed BIMja section 4b injection recipe located; supported-command route; debug-only status. | First-class platform commands if absent; migrate repository recipe after finding its exact current source. The separate BIMja skill was not edited here. |

## Preserved creative capabilities

[Creative production](creative-production.md) preserves vertical social reels, actual model walkthroughs, landscape client films, music-only versions and dialogue-led episodes/teasers. It retains BIMja's branding/tagline, original-asset requirement, speech/caption separation, deterministic compositing, source-based claims, safe-area/layout checks and final-film inspection.

The update removes universal male-voice, network, browser, codec, file-size and runtime assumptions. It honors current voice choices, distinguishes illustrative content from model evidence, avoids blended canonical frames and does not authorize posting, scheduling or external uploads through a production recipe.

## Included executable scope

`scripts/verify_render_manifest.py` validates recorded manifest fields, contiguous frame identity, safe local PNG paths, file integrity/dimensions and evidence limitations without network access. `tests/test_verify_render_manifest.py` checks valid and invalid packages with synthetic local files. This limited helper makes delivery evidence review repeatable; it is not implementation of RND-002 through BLD-002.

Keep future claims separated into **guidance updated**, **helper validated**, **platform implemented**, **device tested** and **project verified**. Advance a platform or project status only with its specific evidence.
