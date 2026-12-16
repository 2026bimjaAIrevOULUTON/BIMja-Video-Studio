# Style guide

## House look

- Dark theme by default: ground #050507, surface #111114, ink #f3f0ea, muted #a6a3a0, accent crimson #e63346. A light theme is available (`"style": {"theme": "light"}`); set a different accent with `"accent": "#RRGGBB"`.
- Type: Inter (display, semibold, regular) and a mono face for kickers and dimensions. Set `BVS_FONT_DISPLAY`, `BVS_FONT_REGULAR`, `BVS_FONT_SEMIBOLD` or `BVS_FONT_MONO` to font files to override. Inter is not bundled; install it on the render machine (SIL Open Font Licence).
- Everything sits inside the preset's safe area. The 9:16 safe area keeps clear of platform buttons at the bottom and right.
- Motion is short and calm: fades of about 0.4 s, small rises, eased slides. Leave annotations on screen long enough to read twice (about 2.5 s for a short label).

## Wording

- Say what the viewer is looking at and why it matters: "Riser A, 600 mm clear", "Plant deck access route".
- Use the client's own terms for levels, zones and systems. Avoid internal codes unless the audience uses them.
- One idea per card. Titles under six words, subtitles under twelve.
- No hype: the wording check fails client and public films that use words such as "shock", "reveal", "insane", "epic", "secret", "hack", "viral" or "ultimate".
- Captions follow speech. Keep narration plain and around 150 words a minute.

## Protected terms

Keep client names, NDA project codes and other protected terms in a deny list **outside** the repository: a `.bvs-denylist` file in the workspace or home folder, or a file named by `BVS_DENYLIST`, one term per line. The wording check reports any match: an error for public films, a warning for internal and client films. Never commit the deny list.

## Grades

`none`, `clean` (default, light contrast and saturation lift), `daylight`, `dusk`, `presentation` (calmer colour for slides), `monochrome`, or a `.cube` LUT path. Grade per segment with the segment's `grade` field.

## Formats

| Preset | Size | Use |
| --- | --- | --- |
| 16:9 | 1920x1080 | YouTube, LinkedIn, presentations, client review |
| 9:16 | 1080x1920 | Reels, Shorts, TikTok |
| 4:5 | 1080x1350 | LinkedIn and Instagram feed |
| 1:1 | 1080x1080 | Square feed |
| 16:9-4k | 3840x2160 | UHD master |
