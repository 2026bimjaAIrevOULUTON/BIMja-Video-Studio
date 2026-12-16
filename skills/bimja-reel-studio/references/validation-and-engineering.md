# Verification, platform engineering and release gates

## Contents

- Finished-film checks
- Branch provenance and build budget
- Architecture, fidelity and safety gates
- Device matrix and performance evidence
- Rollout and rollback

## Finished-film checks

Apply checks relevant to the requested output. Never turn an ordinary film job into a platform rewrite or require every device lane merely to deliver a supported WebGL capture.

| Check | Evidence to retain |
| --- | --- |
| Source truth | Source hashes/revisions; stable-ID shot ledger; separate drawing issue status and model exchange version; sourced claims and illustrative-content list. |
| Model appearance | Source/final comparison at the same camera; checkerboard/UV orientation, per-face finishes, transparency and section behavior; explicit unsupported features. |
| Frame completeness | Canonical manifest, contiguous frame indices, dimensions/hashes, capture-error log and any failed frame. |
| Readability | Viewed stills/contact sheets; important-action and edit-seam inspections; layout/anchor collision checks and definition reading time. |
| Speech | Script/caption timing, no unexplained dropped words, verified dimensions/units/negations/IDs; playback or ASR evidence with its limitations. |
| Audio/video | Probe actual codecs, count, FPS and duration; dialogue loudness/peaks, channel layout and sync checks; regenerate captions after retiming. |
| Delivery | Reopened encoded file and output contact sheets; access to retained frames and requested source files; actual engine and assumptions stated. |

The manifest helper tests file evidence only. Do not use its green result to claim a visual inspection, material approval, real model render or deterministic GPU output. If a recording lacks per-frame snapshots, disclose that; do not fabricate hashes to make it pass a canonical-render workflow.

## Platform engineering is a conditional route

Use the remaining sections when the user explicitly requests rendering implementation, repository changes, release evaluation or benchmarking. Discover the actual repository instructions, source, lockfile, command registry, tests and licence before changes. A report's proposed commands/test names are not installed scripts.

### Verified branch baseline

Immediately before creating a rendering branch, refresh the remote and verify its commit. Do not promote `7e74da7`, a web-page commit count or a remembered SHA to current HEAD.

```bash
set -euo pipefail
git fetch --prune origin
render_base_sha="$(git rev-parse --verify 'origin/main^{commit}')"
git switch --create "render/renderer-adapter-${render_base_sha:0:12}" "$render_base_sha"
git merge-base --is-ancestor "$render_base_sha" HEAD
```

Inspect the working tree first and preserve unrelated work; use an isolated worktree if needed. This recipe assumes the verified repository uses `main`; resolve the actual default branch instead of manufacturing it. If fetch/verification fails, keep the baseline unresolved and do useful read-only work; do not create a falsely current branch.

Generate `build-provenance.json` from execution, with base ref/SHA, head SHA, dirty status, Node/tool versions, capture time and the exact dependency lock hash. Record the build/runtime SHA separately from the branch baseline. CI should fetch the relevant refs, validate the base object and ancestry and retain the provenance artifact. A locally recorded base is not proof that a hosted application runs that revision.

### Preserve the 600 KiB gate

Inspect the current authoritative `scripts/budget.mjs`. The supplied report defines the failing measure as gzip bytes of the initial resource graph loaded from `index.html`, including initial JS/CSS/module preloads, with a threshold of `600 * 1024 = 614400` bytes. Preserve that definition. Raw/Brotli and top contributors are additional diagnostics, not replacement pass criteria.

Keep quality engines, path tracing, HDRIs, WASM/weights and sample models out of the initial graph where the project policy requires lazy assets. Verify the built dependency graph; a source-level `import()` alone is not proof of exclusion. Establish an explicitly accepted secondary lazy-render budget; do not invent its numeric limit. MP4 file size is unrelated to the first-load budget.

### Extend actual CI

Run installed commands from the inspected package. Add new scripts before referring to them as gates. The intended sequence is dependency install, current functional tests, rendering/material/privacy tests, registry-doc generation/check, production build, the existing budget, diagnostics and SBOM/licence checks. Do not report the report's illustrative `test:*` or `docs:generate` names as executed if they do not exist.

Generate command counts/tables from the actual `REGISTRY`, including a stated counting convention for aliases/conditional commands. Remove stale manual counts; neither 105 nor 171 is a permanent constant. Check generated output in CI. Treat the repository's actual licence as authoritative; do not label it open source because it is public.

## Required gates by implementation boundary

| Boundary | Acceptance evidence |
| --- | --- |
| Renderer-neutral adapter | Existing WebGL remains default; versioned immutable snapshot; stable IDs/transforms preserved; no new dependency on quality assets. |
| WebGL coordination semantics | Picking, isolate, clipping/section, BCF camera, walkthrough and federation reference/golden tests pass, including save/load. Numeric/interaction checks complement viewed images. |
| Quality capability | API/adapter/device/limits/init/smoke test succeeds on the actual lane; unsupported lanes remain in WebGL; kill switch works. |
| Browser path tracing | Compatible exact Three/path-tracer/BVH triplet in lockfile; static scene pass; opt-in experimental label; no mandatory core path. |
| Resources | Managed-resource ledger, dedupe and enforced texture/resolution/sample tiers; rejection/degradation of oversized scenes before allocation. |
| Device loss/OOM | Forced failure restores the original WebGL viewport with identical project revision, stable IDs, camera, visibility and clipping; no blank unrecoverable canvas. |
| Materials | Versioned presentation/engineering separation and exact human-proposal audit; protected fields unmodified across all agent execution paths, including nested scripts and spoof attempts. |
| UV/import/export | Seven fixture categories in [material fidelity](material-fidelity.md), explicit missing/derived provenance, checked orientation and genuine Revit fixture. |
| Asset privacy | Local hashed assets, traversal/MIME/dimension bounds, sanitized provenance, no unapproved remote requests during open/render. |
| Frame jobs | Frozen independent snapshots; exact recorded inputs/settings; repeat pass on fixed runner; declared tolerance elsewhere; resumability rejects changed inputs. |
| Encoding | Actual supported config/encoder/muxer smoke test; frames survive failure; no universal MP4/WebM promise. |
| Dependencies/licences | Exact new dependency versions, SBOM/notices and accepted licence terms; no silent proprietary/GPL packaging conflict. |
| Offline adapter | Exact executable/version/device probe, supported interchange fixtures, source-versioned headless Cycles smoke render and recorded denoising/settings. |

Track each gate as passed, failed, not run or blocked with evidence references. A complete implementation plan is not a pass. Synthetic fixtures do not verify a real federation without the actual project inputs.

## Device matrix

Use capability classes, with WebGL mandatory and WebGPU conditional on the real probe. Record browser/OS/driver versions at execution time; do not freeze browser support claims from the report.

| Lane | Required emphasis |
| --- | --- |
| Windows/Chromium, discrete NVIDIA or AMD | Full reference regressions; quality raster/path smoke; resource and loss tests. |
| Windows/Chromium, integrated Intel | Full WebGL; conditional quality; oversized path workloads may refuse gracefully. |
| Windows/Firefox | Full WebGL; quality only if the runtime probe passes. |
| macOS/Safari, Apple Silicon | Full WebGL; conditional WebGPU raster/path smoke. |
| macOS/Chromium, Apple Silicon | Same capability-conditional coverage with separate measured results. |
| Android/Chromium, supported device | Core WebGL; initially restricted preview profile for optional quality. |
| Linux/Chromium or Firefox | WebGL required; WebGPU informational until that lane is explicitly promoted. |
| VM/software/disabled acceleration | Supported fallback bounds or an actionable unsupported-render message; no endless quality initialization. |

Do not call all lanes passed from a headless software render. A valid fallback on an unsupported device is different from successful hardware WebGPU rendering.

## Benchmark evidence

Publish only measured BIMja values. Record build SHA/dirty state, dependency versions, browser/OS, CPU/GPU/driver, resolution/DPR, fixture/hash, element/triangle/draw-call/geometry/material/texture counts, cache state and complete rendering settings. Use at least five repeated runs for time-based results, retain raw JSON, and state variance/limitations.

Measure initial gzip/raw/Brotli bytes, interactive/load time, first raster frame, raster frame-time p50/p95, quality initialization, samples/second, fixed-sample completion, managed-resource estimate, loss/error events and output comparison. Explain which quantities were estimated rather than measured. Do not call a resource estimate free VRAM.

The report proposes flagging a statistically credible regression greater than 10% in reference WebGL median frame or load time on a fixed runner. Treat this as the proposed project tolerance unless adopted; explain measurements and the actual approved gate. Avoid a universal FPS promise for path tracing.

Twinmotion, D5 and Unreal can be feature references, but their hardware requirements and vendor benchmarks do not establish BIMja equivalence. Do not reuse the uploaded recipe's old frames-per-second or render-time observations as current benchmarks.

## Rollout and rollback

Land foundations first: provenance/budget, the WebGL adapter, material contracts and material authorization. Then verify fidelity/assets. Add opt-in quality raster, then experimental path tracing. Promote deterministic final/video workflows only after frame, codec and loss gates pass. Add external Blender only after its capability/interchange/licence gates pass. Browser OIDN evaluation does not block the supported routes.

Keep the old WebGL renderer independently instantiable, quality chunks lazy and switches separable. Use additive/versioned appearance fields so model coordination does not require a quality engine or rollback migration. A failed quality release must not block opening models, BCF, sectioning or walkthrough. Preserve project state, failed-job evidence and completed frames during rollback.

For implementation references, use the actual repository and primary upstream documentation linked in the other references. The user's 5 December 2026 report is the source of this programme; this document does not independently certify current repository HEAD, APIs, CI or device support.
