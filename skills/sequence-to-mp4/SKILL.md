---
name: sequence-to-mp4
description: Turn a rendered image sequence (Navisworks, Blender, Unreal, Twinmotion and similar) into a clean MP4, including frame-rate conversion of low-frame-rate renders such as 6 fps output to 24 fps by motion interpolation, frame blending or frame repeat. Use when a user has a folder of numbered frames, a choppy low-frame-rate walkthrough, or asks to make a render play smoothly.
---

# Image sequence to MP4

Use the `bimja-video-studio` MCP tools when connected, otherwise the `bvs` command line from this repository.

## 1. Inspect

`inspect_sequence` / `bvs inspect FOLDER` reports the numbering pattern, frame count, size and missing frames. Navisworks writes names such as `frame_00000.png`; Unreal writes `Shot.0001.png`. Both are found automatically. If a folder holds more than one sequence, pass `prefix`.

Ask, or read from the export settings, the frame rate the frames were rendered for. A 10 s Navisworks animation exported as 60 frames is 6 fps.

## 2. Fix the frame rate (when below 24 fps)

`retime_sequence` / `bvs retime FOLDER out.mp4 --from 6 --to 24 [--mode MODE]`

| mode | Result | When to use |
| --- | --- | --- |
| `interpolate` (default) | FFmpeg motion-compensated interpolation invents in-between frames. Smoothest camera moves. | Most walkthroughs and orbits. |
| `blend` | Cross-dissolves neighbouring frames. Soft motion, never warps. | Shots where interpolation warps. |
| `repeat` | Holds each frame. Exact frames, steppy motion. | Technical reviews where every frame must be a true render. |

**Tell the user every time interpolation is used:** thin parts (railings, mullions, cables, grid lines) and fast camera turns can warp or smear. Offer `blend` or `repeat` for any shot that does. With `compare: true` (`--compare`), all three versions are written to one folder so the user can pick per shot.

Interpolation is slow (roughly 20 s per 4 s of 1080p output on a small cloud machine) and more frames in the source give a better result: if the user can re-export at 12 or 24 fps, that beats any interpolator.

Optional AI interpolation: with `engine: "rife"` (`--engine rife`) and the `rife-ncnn-vulkan` binary installed (MIT licence; set `BVS_RIFE` or put it on `PATH`), the tool doubles frames with RIFE for power-of-two steps such as 6 to 12, 24 or 48 fps. Without it, the tool falls back to FFmpeg and says so in `notes`. RIFE handles large motion better but has the same weakness on thin parts. It needs a Vulkan GPU and is not bundled.

Inside a film recipe, set `"retime"` on the `sequence` segment instead; the renderer applies it before reframing and annotations.

## 3. Encode

`sequence_to_mp4` / `bvs encode FOLDER out.mp4 --fps 24 [--preset 16:9 --fit pad]` writes H.264 High, yuv420p, BT.709 tags and faststart, crf 17. Missing frames are held from the previous frame and reported. Use `hold_last` for a still at the end. Odd sizes are padded to even. Linear EXR frames are converted for display.

## 4. Check

`check_video` / `bvs check out.mp4` confirms codec, pixel format, size, duration and (when there is audio) loudness. Then go on to the [film workflow](../bimja-video-studio/SKILL.md) for titles, annotations and narration.

Use only the user's own approved renders or synthetic samples (`make_sample_sequence`). Never copy client renders into a repository or a public location.
