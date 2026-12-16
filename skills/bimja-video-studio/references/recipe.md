# Recipe guide

A recipe is one JSON object. `bvs schema` (or `recipe_schema`) prints the full schema; this page explains the parts you will use most. Relative paths resolve against the recipe's folder (or the MCP workspace for an inline recipe).

## Skeleton

```json
{
  "title": "Level 02 coordination review",
  "audience": "client",
  "presets": ["16:9", "9:16"],
  "fps": 24,
  "grade": "clean",
  "transition": {"type": "fade", "duration": 0.6},
  "timeline": [
    {"type": "opener", "duration": 3, "kicker": "DESIGN REVIEW", "title": "Level 02", "subtitle": "Services coordination"},
    {"type": "sequence", "path": "renders/orbit", "fps": 6, "retime": "interpolate", "label": "Orbit",
     "overlays": [
       {"type": "callout", "target": [0.47, 0.25], "label": "Riser A", "at": 0.6, "duration": 2.4},
       {"type": "highlight", "box": [0.38, 0.5, 0.64, 0.74], "label": "Plant deck", "at": 1.2, "duration": 2.4}
     ]},
    {"type": "end_card", "duration": 3, "title": "Next steps", "lines": ["Confirm riser sizes", "Issue for coordination"]}
  ],
  "overlays": [{"type": "lower_third", "title": "Coordination review", "subtitle": "Level 02", "at": 3.4, "duration": 3}],
  "progress_bar": false,
  "audio": {
    "music": "music/bed.wav",
    "narration": {"provider": "placeholder", "lines": [
      {"text": "This view shows the riser zone on level two.", "segment": 1, "offset": 0.3}
    ]}
  },
  "captions": {"burn": true, "sidecar": true, "from_narration": true},
  "output": {"name": "level02_review", "crf": 18, "x264_preset": "medium"}
}
```

## Timeline segments

| type | Purpose | Key fields |
| --- | --- | --- |
| `opener` | First card | `title`, `subtitle`, `kicker`, `duration`, `background` (`grid`, `plain`, `image`) |
| `title` | Section card | as opener, plus `align` (`left`, `center`) |
| `end_card` | Closing card | `title`, `lines` (up to 6), `logo` |
| `sequence` | Numbered image folder | `path`, `fps` (rate the frames were rendered for), `prefix`, `hold_gaps`, `retime` |
| `video` | Clip | `path`, `keep_audio` |
| `still` | Single image | `path`, `duration` |

Footage segments also take: `fit` (`blur` fills the frame with a soft copy behind the picture, `pad` adds bars, `crop` fills by cropping), `focus` (crop centre, 0 to 1), `push_in` (slow zoom, 0 to 0.3), `speed`, `trim` `[start, end]` in source seconds, `hold` (freeze the last frame), `grade`, and `retime`.

`retime` matters when the source rate is below the film's `fps`:

- `interpolate` (default): motion-compensated in-between frames. Smoothest, but thin parts (railings, mullions, cables, grid lines) and fast camera turns can warp.
- `blend`: cross-dissolves neighbouring frames. Soft, never warps.
- `repeat`: holds each frame. Exact but steppy.

Every segment can carry `transition_in` (`{"type": "dissolve", "duration": 0.8}`) to override the recipe default, its own `overlays` (timed from the start of that segment) and a `label` for reports.

## Overlays

Times (`at`, `duration`) are seconds within the segment, or within the film for top-level `overlays`.

| type | Fields | Notes |
| --- | --- | --- |
| `lower_third` | `title`, `subtitle`, `position` | Name strap on a plate with an accent bar |
| `callout` | `target` [u, v], `label`, `side` | Ring marker, elbow leader and label; stays inside the safe area |
| `highlight` | `box` [x0, y0, x1, y1], `shape`, `dim`, `label` | Dims the rest of the frame; drawn under other annotations |
| `dimension` | `a`, `b`, `text` | Architectural dimension line with ticks |
| `north` | `rotation`, `corner` | North arrow |
| `note` | `text`, `position`, `plate` | Free text; canvas coordinates |
| `logo` | `path`, `corner`, `height`, `opacity` | Image overlay |

On footage, `target`, `box`, `a` and `b` are **source coordinates**: (0, 0) is the top-left of the render, (1, 1) the bottom-right. The renderer maps them through the reframe, so one recipe works for 16:9 and 9:16. Pick them from a still: open a frame with `contact_sheet` or `bvs contact`, estimate the fraction across and down. A `push_in` moves the picture, so annotations sit on the first frame of the shot; avoid combining them.

## Audio and captions

- `audio.music`: a music file, looped to length, faded in and out (`music_fade_in`, `music_fade_out`), at `music_gain_db`, and ducked under narration when `duck` is true.
- `audio.narration.lines`: each line starts at `at` (film seconds), or at `segment` + `offset`, or right after the previous line.
- `audio.narration.audio`: one pre-recorded file for the whole voiceover starting at `start`; lines then only drive captions.
- The mix is normalised to `loudness` (default -14 LUFS) with a `true_peak` ceiling (default -1.5 dBTP).
- Captions come from narration lines (`caption` overrides the spoken text) and from `captions.events`. They are chunked to the preset's line length, burned in with a translucent plate, and written as an SRT next to each film.

## Outputs

For each preset: `NAME_16x9.mp4` (H.264 High, yuv420p, BT.709 tags, AAC 48 kHz, faststart), `NAME_16x9.srt`, `NAME_16x9_contact.png`, and one `NAME_report.json` with the segment ledger, narration timing, loudness measurements, delivery checks, wording findings and warnings.
