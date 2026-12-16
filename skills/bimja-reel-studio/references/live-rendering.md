# Live BIMja capture and optional quality rendering

## Establish the actual capture surface

Discover the running build's commands, argument schemas and capability results. Record project/model revision and the actual deployed source SHA when exposed. A local checkout's SHA is not evidence that a remote tab runs that build. If the runtime SHA is unavailable, record that limitation and the app URL/build identifier; never substitute a historical merge marker.

Use the supported camera/viewpoint, isolate, section, timeline, render and export commands only if the current host exposes them. Their names in the engineering report are concepts until discovered. Preserve the saved native project and, for a supplied federation, its source hashes and stable-ID namespace. A needs-viewer command cannot be promised in a headless session without that capability.

Write a shot ledger with source file/hash, project revision, element IDs, camera/viewpoint, visibility, clipping, timeline time, actual renderer and footage class. Keep annotations in a compositing layer. Derive agent activity counts from the attributed command log, not team membership or a story script. A roster is not proof that those agents executed work.

Capture different useful views: site/context, floor, component, interface, section and drawing detail. Coordinate callouts with narration. Before capture, check that clipping, dimensions, identity tags and existing engineering data remain correct. Save and restore camera/visibility/section state through the supported surface when available.

## Preserve the WebGL reference

The report's architecture keeps the current Three.js `WebGLRenderer` as the canonical interaction renderer and makes quality adapters consumers of model semantics. A `WebGPURenderer` using its own WebGL backend is not equivalent evidence of preserving that original viewer.

The reference must continue to open the project, pick by stable ID, isolate, section, restore BCF cameras, walk through and federate without downloading quality chunks. A quality renderer must not own model mutations. Do not introduce another Three.js build into the page or swap shared materials to make a shot prettier.

Three's [WebGPU migration guide](https://threejs.org/manual/pages/webgpurenderer) documents differences in custom shaders and post-processing. Treat every dependency upgrade as a tested compatibility change, not a renderer rename.

## Optional WebGPU route

Maintain independent `qualityRendererEnabled`, `pathTracingEnabled` and `externalAssetDownloadsEnabled` controls. Quality and path tracing stay off until their acceptance gates pass and the user opts in. External acquisition always remains per-operation consent; a feature switch is not asset consent. A supported kill switch such as `quality=off` must preserve a route to WebGL; do not claim such a switch exists until verified in the build.

Before offering quality mode, verify all of the following in the actual browser/runtime:

1. The secure-context/API condition and adapter availability.
2. Device creation, required limits and features, and renderer initialization.
3. A small render self-test, including successful output and disposal.
4. Error scopes, out-of-memory reporting and a device-loss handler.
5. Restoration of the same camera, clipping, visibility and semantic IDs in the original WebGL viewer if quality initialization or rendering fails.

Checking `navigator.gpu` alone is insufficient. Missing WebGPU is a recoverable capability result. Do not force unsupported browser flags or tell the user that changing GPU preferences has proved support.

For experimental browser path tracing, verify and pin the exact Three.js, path-tracer and BVH versions together. The [upstream path tracer](https://github.com/gkjohnson/three-gpu-pathtracer) warns that its WebGPU route is unstable and depends on changeable BVH APIs. Follow the installed version's API; do not copy a current sample into an older application. State experimental status on output evidence. A static canonical scene must pass before animation or large federations.

## Resources and failure recovery

Estimate managed allocations before starting: unique geometries and vertex/index bytes, triangles, draw calls, BVH bytes when known, decoded textures, mip chains, environment maps, render targets and accumulation buffers. Deduplicate by content hash. Report unknowns rather than presenting the estimate as free VRAM.

Use explicit preview/balanced/final profiles with measured texture dimensions, resolution and sample targets. These are job settings, not guaranteed device capacity. Compare individual allocations with adapter limits and the total ledger with the selected project/device budget. Refuse or reduce an oversized job before allocation; do not claim a specific threshold has passed without a test.

On device loss, compilation failure or OOM: stop accumulation, preserve the immutable input/job evidence and completed frames, release quality resources and restore WebGL. Mark the failed frame for rerender. Do not silently mix WebGL frames into a sequence labelled path-traced; use a new job/segment manifest if the engine changes. A forced-loss test must prove unchanged project revision, stable IDs and recovered viewport state.

## Frozen final frames

Keep interactive 4D playback in the reference raster viewer. For final output:

1. Resolve the exact frame time and freeze the [snapshot](render-contracts.md), including model, camera, visibility, clipping, surfaces and assets.
2. Hash the input, set the frame seed and quality settings, and rebuild/reset accumulation as required by that adapter.
3. Keep the scene fixed until the target samples or recorded completion condition is reached.
4. Save the lossless frame and output hash, then append a completed manifest entry.
5. Advance to the next independently frozen frame. Resume only when prior input/config hashes match.

Verify equivalent inputs on the same reference runner. Across GPUs, specify a numeric/perceptual tolerance; do not promise identical pixels across different hardware/drivers. Tonemapping, exposure, color space, alpha and denoiser settings are part of the recorded input.

## Located legacy recipe

The uploaded `bimja-reel-studio.skill` delegates live footage to the separate BIMja skill's section 4b. The installed personal `bimja` skill inspected on 5 December 2026 contains **“Recording the 3D view for video”** under that section: it directly drives `window.__bimjaViewer` and injects lighting, environments, material adjustments and clipping by mesh heuristics. This locates the source that was unresolved in the report; it does not prove a matching current repository recipe exists.

For Reel Studio, replace that production route with discovered first-class commands and explicit render adapters. Direct viewer access remains unversioned debug-only on an isolated copy when specifically needed for debugging. Never use it to bypass material approval, derive engineering identity from mesh color, or imply a capability is supported. If the required command/adapter is missing, report the specific engineering gap; do not silently fall back to injection. This skill update does not alter the separate BIMja skill or implement those commands.
