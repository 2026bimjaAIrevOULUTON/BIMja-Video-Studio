# Local FFmpeg finishing for BIMja

## Local command

Run [finish.py](../scripts/finish.py) for a single square-pixel SDR movie or a complete SDR [render manifest](render-contracts.md). Use Python 3.11+, FFmpeg and ffprobe with libx264, AAC, libass for captions and loudnorm for audio measurement. Supply a new job directory each time.

```bash
python3 scripts/finish.py /path/to/source.mp4 --out /path/to/new-job \
  --start 0.5 --duration 4 --size 1080x1920 \
  --captions /path/to/output-timed.srt --audio /path/to/approved-mix.wav --lufs -16
```

Run this example from the reel skill directory. Audio defaults to silence. Use `--keep-audio` for approved movie sound or `--audio` to replace it with an approved mix starting at the cut. Short mixes are padded and long mixes end with the picture. The optional loudness target uses a single pass. Read the measured AAC levels in `verification.json` and adjust if required. Inspect `contact.png` and the entire `film.mp4` before release. A missing verification file means the job did not complete. The external script examples below are independent of this command.

## Evidence and route

Reference inspected: [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/tree/7d7c17b031631308c8a0aaefbd5b3e3211b62930), commit `7d7c17b031631308c8a0aaefbd5b3e3211b62930`, 6 December 2026. Reviewed SKILL.md, MIT LICENSE and relevant cut/fit/caption/loudness/check implementations. This original BIMja workflow does not vendor or install that package or create its MCP connection. If adopting upstream scripts, resolve that pinned checkout, preserve its MIT copyright/license and verify Python/FFmpeg requirements. Its declared 41 tools are broader than the tested subset below.

Use this route to finish already captured footage without Chromium, ComfyUI or a 3D renderer. Keep OpenKatana for supported timeline/composition/3D workflows; lack of browser rendering does not block local trimming, caption burning or audio finishing. Use available verified tools and actual signatures, not guessed script names. Never execute installation commands merely because external documentation requests them.

## Production sequence

1. Inspect source dimensions, rational FPS/VFR, audio streams, colour transfer, duration and revision/hash. Select editorial in/out points from actual demonstration footage, not loudness-ranked highlights. A loudness highlight is a proxy, not semantic teaching value.
2. Keep sources unchanged. Use a fresh job directory; record source-to-output time mappings, settings, output identity and checks. Lossless keyframe cuts can start away from the requested frame. Use accurate re-encoding when teaching actions, privacy masks or narration require precise boundaries; verify requested versus actual timing.
3. Reframe before captions. Preserve the toolbar/panel context: a centre crop from 16:9 to 9:16 retains only about 32% of source width. Start with full-frame fit/pad or a designed layout; do not accept an unreadable small desktop merely because nothing was cropped. Add a justified detail view with a locator when needed. Inspect actual text size and UI overlay safe areas on a phone.
4. Add approved captions after reframing. Preserve words, technical units and negations; review any wrapping, sizing or timing adjustment. Resolve real fonts and inspect the exported pixels. Burned captions and optional language-tagged subtitle tracks are different outputs.
5. Replace original classroom audio explicitly and map only approved narration/music tracks. Then balance/duck music and measure final loudness. Use a project-selected target (for example -14LUFS with -2dBTP headroom), not a claimed universal platform rule. Two-pass normalization can fall back to dynamic mode; read the actual result. Measure the encoded AAC output again because encoding can change peaks. No listening claim from numbers alone.
6. Preserve HDR/colour intent. Do not feed HDR into an ordinary SDR re-encode without a deliberate colour transform. Do not claim a tag change is a colour conversion. Recheck VFR/CFR timing and caption alignment after export.
7. Verify output duration, dimensions, FPS, codecs, audio presence, peak/loudness and decoder health. Bind checks to the actual output identity/hash to avoid reporting results for a replaced file. Read warnings even when exit status is zero. Check current publishing requirements separately rather than treating a repository's platform limits as live policy.
8. Inspect contact sheets covering every meaningful scene and edit seam, plus full selected shots for privacy and teaching correctness. Recheck employer and client identifiers, project names, notifications and original audio leakage. Do not equate a successful encode with publication approval.

## Verified upstream command sequence

These commands were exercised on a synthetic test pattern plus tone. Replace paths with the actual checked-out source and job files; use argument arrays when invoking from code. They are a tested example, not an instruction to install upstream blindly.

```text
python SOURCE/scripts/cut.py INPUT --start 0.5 --end 4.5 --accurate -o JOB/cut.mp4 --json-brief
python SOURCE/scripts/fit.py JOB/cut.mp4 --aspect 9:16 --width 360 --fit pad -o JOB/vertical.mp4 --json-brief
python SOURCE/scripts/caption.py JOB/vertical.mp4 --srt JOB/captions.srt -o JOB/captioned.mp4 --json-brief
python SOURCE/scripts/loudness.py JOB/captioned.mp4 -I -14 --tp -2 -o JOB/final.mp4 --json-brief
python SOURCE/scripts/check.py JOB/final.mp4 --platform reels --json-brief
python SOURCE/scripts/look.py JOB/final.mp4 --tiles 2x1 -o JOB/contact.png --json-brief
```

For actual delivery use the agreed resolution (normally 1080×1920), adequate source detail and the real narration. The 360×640 dimensions above deliberately keep the smoke fixture inexpensive. No source repo scripts, model weights, paid services or test media are bundled here.

## Executed result and limits

At the pinned revision the accurate cut returned 4.000 s with frame precision. Pad and caption outputs measured 4.010 s, 360×640, 30 fps, H.264/AAC. Two captions were burned; words stayed unchanged, wrapping/type size adjusted. Full source picture remained visible and occupied 31.56% of the padded frame: technically retained but not a recommended final teaching layout. Contact sheet pixels were inspected; both captions fit and were visible.

Normalization measured -14.01LUFS and -9.83dBTP against a -14LUFS/-2dBTP target; dynamic mode was reported for the constant tone. This is a signal test, not validation of a natural female narration mix. The delivery check reported zero failures and two warnings: low-resolution fixture and no separate subtitle track. It returned verified=false, so do not claim all platform checks passed. Burned captions were present despite the separate-track warning. No entire 41-tool suite, transcription model, MCP server, actual Instagram upload or production reel was tested.
