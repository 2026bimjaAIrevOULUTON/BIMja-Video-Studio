# Narration and captions

## Providers

| provider | What it does | Cost and licence |
| --- | --- | --- |
| `placeholder` | Timed silence at about 150 words a minute. Use it to lock pacing and captions before a voice exists. | Free. Flagged in warnings so it is not delivered by mistake. |
| `file` | One recorded file (`narration.audio`) or one file per line (`lines[].audio`). | The user's own recording. |
| `piper` | **The default voice for client films.** Local neural text to speech. `pip install piper-tts`, then `bvs voices download` fetches the default voice `en_US-ljspeech-high`. `voice` takes a voice name from the voices folder (`BVS_VOICES`, default `~/.cache/bvs/voices`) or a path to a `.onnx` model; `rate` (`+10%`, `-5%`) sets the pace. | Free and offline; nothing leaves the machine. Piper is GPL-3.0 and is run as a separate program, never bundled. Voice terms are below. |
| `edge-tts` | Microsoft Edge online voices through the unofficial `edge-tts` client. Default voice `en-GB-SoniaNeural`. | Free, needs internet, and sends the script to Microsoft. Microsoft publishes no licence for using this service outside the Edge browser, so it is for internal drafts only: client and public films refuse it. |
| `elevenlabs` | ElevenLabs API. Needs `ELEVENLABS_API_KEY`; `voice` is a voice id; `ELEVENLABS_MODEL` defaults to `eleven_multilingual_v2`. | **Billed to the user's account. Get the user's yes before every render that uses it.** Check the voice's licence for commercial use. |

## Piper voices and client work

Each Piper voice carries the terms of the recordings it was trained on, and a voice fine-tuned from another voice also carries that voice's terms. The render checks the voice against this list: a voice marked "no" stops a client or public render, and an unchecked voice gives a warning. `bvs voices` (or the `list_voices` MCP tool) prints the list.

| Voice | Client work | Why |
| --- | --- | --- |
| `en_US-ljspeech` (high, medium) | Yes, the default | Trained from scratch on LJ Speech, which is public domain. |
| `en_US-lessac` (all) | No | The Lessac Blizzard 2013 corpus licence forbids commercial use. |
| `en_GB-jenny_dioco` | No | The Jenny recordings allow commercial use with attribution, but this model was fine-tuned from lessac. |
| `en_GB-alan` | Unchecked | The model card points to a Mimic 3 voice without stating terms. |
| Any other voice | Unchecked | Read its `MODEL_CARD` in the piper-voices collection before client use, then add it to `voices.py`. |

Piper voices turn text into sounds with espeak-ng, which is GPL-3.0. Piper's author has said he does not know whether that licence reaches the generated audio. Most legal readings treat program output as not covered, but this is not settled.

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
