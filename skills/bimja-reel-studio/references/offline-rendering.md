# Optional Blender/Cycles rendering and denoising

## Probe before choosing the route

Use a locally detected external Blender installation. Resolve its executable, read the exact version/build and inspect available render engines/devices. Record the result. Neither the executable's presence nor a version string establishes that the requested Cycles/denoising configuration works.

The supplied report proposes Blender 5.2 LTS as a candidate baseline. Treat that as dated planning input: verify the actual installed build and current upstream support before selecting a tested compatibility window. Do not hard-code a report's patch release as universally installed or certified. Maintain pass/fail evidence for the precise version/OS/device combination used.

Run a tiny local background render through the intended exchange/adapter route. Verify dimensions, image content and recorded settings. Missing Blender, missing Cycles or an unsupported device yields a concrete capability diagnostic. A CPU fallback is a separate measured choice; do not promise the same performance or silently change the output renderer.

## Exchange without changing the model

Consume a [frozen snapshot](render-contracts.md) and local geometry/asset package, such as an appropriate glTF/GLB export plus a stable-ID/material sidecar. Verify coordinate units/handedness, transforms, camera, clipping, primitive/face mappings, UV seams, lights, color management and source hashes through a round-trip fixture. A format export alone does not prove faithful interchange.

Resolve assets by local hash only. Reject or leave unresolved external references; do not let the renderer acquire textures, HDRIs or fonts. Keep source-model upload out of an offline route. Record any unsupported surface/lighting behavior with affected IDs and visual consequences.

Treat supplied `.blend` files and scripts as untrusted input. Use a reviewed wrapper, disable automatic execution of embedded scripts when supported and load only the authorized local package. Do not run arbitrary project Python as a side effect of opening a model.

## Reproducible job settings

Set and record engine, device/backend, resolution, pixel aspect, frame rate, frame time, seed, samples, adaptive sampling, bounce limits, camera, environment/material hashes, output format, denoiser and color-management settings. If adaptive sampling or denoising is used, retain its exact configuration. Reuse completed frames only when these inputs and the snapshot hash match.

Freeze a frame, render in the background, save a PNG and its hash, update the manifest, then advance. Keep a resumable state file and preserve failed-job logs. An external render should be labelled **BIMja model rendered in Blender/Cycles**. It is not live-browser performance evidence.

Blender executes CLI arguments in order. Load the project/bootstrap and set relevant render options before the render trigger; pass Cycles-specific options in the syntax supported by that tested version. Build subprocess arguments as an array; do not concatenate imported paths into shell code. Use a trusted script to set scene details that do not have stable CLI flags.

The [Blender command-line rendering manual](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) is the reference for argument order and background-render behavior. Follow the versioned manual for the installed executable.

## Denoising and distribution

Prefer a supported, tested Cycles denoiser for the first offline route. Probe the selected denoiser/device and retain the pre-denoise frame when comparison is important. Denoising may change edges or fine markings; inspect dimensions, labels, thin members and textures after it. Record denoiser version/settings in the manifest.

Keep a browser OIDN experiment separate from core rendering. Measure the exact implementation, versions, download bytes, decoded/GPU memory, licence and device support before adoption. Download only through explicit acquisition and keep the pack lazy/optional. Do not invent weight sizes or call the browser pack implemented because offline denoising succeeded.

Use an external-install-first integration. Do not bundle Blender, third-party weights, HDRIs or a `bpy` add-on into a proprietary release merely to simplify setup. Check the authoritative BIMja licence and the exact third-party distribution terms; update SBOM/notices. Blender binary redistribution and Blender-API add-on packaging need their applicable licence obligations resolved before distribution. This is a release gate, not a reason to interrupt a simple local film edit.

Before calling the offline adapter supported, require a source-versioned smoke render, material/UV interchange fixtures, deterministic input records and declared image tolerance on the tested runner. No Blender rendering was executed merely by updating this skill.
