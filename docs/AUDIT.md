# Repository audit (16 December 2026)

All repositories on the owner's GitHub account were read for video, motion graphics, caption, narration and annotation code. One repository under a non-disclosure agreement was deliberately not opened, and nothing from it is used here.

| Repository | Video-related work found | Licence | Reused here |
| --- | --- | --- | --- |
| bimja-reels | Creative Studio plugin: Reel Studio skill (manifest verifier, FFmpeg finishing rules: -14 LUFS, contact sheets, reframe before captions) and OpenKatana editing skill (pinned bridge, 75-operation catalog) | MIT | Already merged to main through PR #1; finishing targets and contact-sheet review carried into the toolkit |
| vigilant-potato | Video MCP service: probe, normalise with pad, crop or blur, drawtext captions, concat, xfade with audio crossfade, duration check, SHA-256; content pipeline with zoompan stills, music bed, edge-tts voice with silence fallback | No licence file (owner's own) | Re-implemented: blur-fill reframing, xfade chain, verification and hashes, silent-voice fallback idea, music bed |
| BIMja-Rendering-And-viz-platform- | Navisworks frame export to MP4 (frame_%05d.png, crf 17, even-size pad); Blender MP4 | MIT | Navisworks numbering and encoder settings |
| BIMja-Unreal | PowerShell encoder that detects Shot.0001.png sequences | No licence file (owner's own) | Unreal numbering detection |
| jarvis-content-forge | Four-scene overlay and narration model, silent WebM output, an ElevenLabs voice choice | No licence file (owner's own) | Scene-plus-narration structure informed the recipe; no voice id copied |
| linkedin-growth--bimja | Brand tokens (colours, Inter and Poppins, safe area) and storyboards | No licence file (owner's own) | Dark theme colours and safe-area margins |
| tooling | Voice relay service, no media code | MIT | Nothing |
| BIMja-platform | Photo captions in the site app only | Proprietary | Nothing |
| BIMja--screencast-, BIMja-blendersteroids-, bimja-site, youtube2mp3, xtr-telegram, supreme-octo-engine, bimjaagenticbimos, bim-agentic-rag-apps, ppmsbdhksl, WEDDING-APP- | No video editing or annotation code (youtube2mp3 extracts audio only) | Various | Nothing |

The older claude.ai project for Vastu explainer reels was also checked; it holds no files, chats or instructions to bring across.

No copyleft code was copied. Piper (GPL-3.0) and edge-tts (LGPL-3.0) are invoked as separate programs only.
