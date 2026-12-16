# Narration and captions

## Providers

| provider | What it does | Cost and licence |
| --- | --- | --- |
| `placeholder` | Timed silence at about 150 words a minute. Use it to lock pacing and captions before a voice exists. | Free. Flagged in warnings so it is not delivered by mistake. |
| `file` | One recorded file (`narration.audio`) or one file per line (`lines[].audio`). | The user's own recording. |
| `piper` | Local neural text to speech. Set `BVS_PIPER` to the piper binary and `voice` to a `.onnx` voice model. | Free and offline. Piper is GPL-3.0; it is called as a separate program, not bundled. Check each voice model's own licence. |
| `edge-tts` | Microsoft Edge online voices through the `edge-tts` command. Default voice `en-GB-SoniaNeural`. | Free to call, needs internet. LGPL-3.0 tool, called as a separate program. Check the service terms before commercial delivery. |
| `elevenlabs` | ElevenLabs API. Needs `ELEVENLABS_API_KEY`; `voice` is a voice id; `ELEVENLABS_MODEL` defaults to `eleven_multilingual_v2`. | **Billed to the user's account. Get the user's yes before every render that uses it.** Check the voice's licence for commercial use. |

`bvs capabilities` lists which providers are installed. Generated lines are cached by text, voice and rate, so re-renders do not regenerate unchanged lines.

## Timing

- Give each line a `segment` and `offset` so it moves with the edit. Use `at` only for a fixed point.
- Leave about 0.3 s after a cut before a line starts, and finish lines before the next cut where you can.
- The render report lists each line's start and length and warns when lines overlap or run past the end.

## Mix

- Music sits at `music_gain_db` (default -16 dB) and ducks under the voice.
- The finished mix is normalised in two passes to -14 LUFS integrated with a -1.5 dBTP ceiling. Change `loudness` for other targets (for example -16 for podcasts, -23 for broadcast).
- Source audio from video segments is off unless `keep_audio` is true.

## Captions

- Captions are on by default: burned in and written as SRT.
- They split into one or two lines per cue at the preset's line length (42 characters for 16:9, 30 for 9:16).
- Use a line's `caption` to show cleaner text than what is spoken (for example digits for numbers).
- Add on-screen text that is not spoken with `captions.events`.
- Set `captions.burn` to false for platforms that take an SRT upload instead.
