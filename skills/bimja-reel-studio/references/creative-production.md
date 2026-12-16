# Creative production

Use this reference for storytelling, narration, graphics, editing and media verification.
Read [live-rendering.md](live-rendering.md) for platform capture, [material-fidelity.md](material-fidelity.md) before changing finishes, and [render-contracts.md](render-contracts.md) for canonical frames and provenance.
Use [offline-rendering.md](offline-rendering.md) for external renderers and [validation-and-engineering.md](validation-and-engineering.md) for platform implementation and release evidence.

## Contents

- Production modes and scope
- Claims and footage identity
- Brand and composition
- Script and timing
- Voice and pronunciation
- Music and mix
- Deterministic standalone graphics
- Live platform demonstrations
- Landscape client films
- Animated story episodes
- Music-only and teaser variants
- Render, inspect and deliver

## Production modes and scope

- Select the requested mode from the brief: vertical reel, real platform demonstration, landscape client film, or animated story episode.
- Use 1080 × 1920 and approximately 60 seconds as a vertical-reel starting point; follow the requested delivery format and duration.
- Use 1920 × 1080 for landscape films when suitable; plan story episodes around the requested runtime rather than a fixed frame count.
- Record audience, language, aspect ratio, rational frame rate, voice preference, source assets and output variants before production.
- Reuse accepted branding and voices. Ask only for missing information that materially affects the result; do not require repeated approval of accepted choices.
- Inspect the current execution tools, media codecs, available fonts and audio/render capabilities. Treat older environment recipes as historical examples.
- Use existing local assets where possible. Resolve remote acquisition and usage rights before incorporating external assets.
- Creating a film does not itself authorize publishing, messaging, uploading project data to another service or scheduling social posts.

## Claims and footage identity

- Keep a claim ledger with the exact displayed/spoken claim, source, source date and status: verified, illustrative, proposed or unresolved.
- Check technical definitions against applicable authoritative sources. Do not copy an old definition or command count merely because a previous reel used it.
- Verify current platform capability against the available build, registry and actual output. Use measured command-log counts only.
- Label invented figures, indicative programmes, approximate context and reconstructed buildings clearly; check arithmetic and consistency across scenes.
- Do not invent clients, partnerships, classification codes, certifications, testimonials, performance numbers or approval status.
- Distinguish **captured BIMja viewport**, **BIMja snapshot rendered by a named external engine**, and **illustrative animation** in the production record and relevant on-screen disclosure.
- Do not call a synthetic hologram or Blender frame a live BIMja render. Identify a reconstruction even when it resembles a real building.
- Show clash clearance, cost certainty, material compliance or construction readiness only to the extent established by actual evidence.
- Label scripted clash-counter changes and simulated sensor temperatures illustrative. A polished animation cannot establish a clash-free model or a connected digital twin.
- Explain LOD as a defined development/reliance requirement; do not imply that adding visual detail alone establishes LOD 500 or field verification.
- Keep drawing issue status and model exchange version separate when displaying deliverables.

## Brand and composition

- Preserve the BIMja name and core line: “IT’S NOT AI BIM. IT’S AGENTIC BIM.”
- Use authentic supplied wordmark and mascot assets. Do not redraw an approximate logo or silently substitute a new mascot.
- Search authorized existing assets before asking for missing originals. If extracting from a prior user-owned film, record the source and inspect the recovered edges at output size.
- Use the white BIMJA wordmark where the supplied artwork does; spell the brand BIMja in prose and pronounce it “bim-jah.”
- Choose the technical style for suitable social/product work: near-black `#050507`, crimson `#E63346`, lime `#C8FF3D`, cyan `#5ADCFF`, and warm white `#f3f0ea`.
- Choose the classic formal style for appropriate corporate/client work: near-black, restrained crimson/white, drafting linework, slower transitions and minimal glow.
- Use Poppins/Inter/monospaced accents or Lora for the formal style only when available and permitted; verify font loading before capturing frames.
- Keep text, leaders and fine linework outside bloom/glow layers. Measure contrast on the actual background of each shot.
- For a 1080 × 1920 composition, start with text inside x 72–1008 and y 110–1700, then check the target platform's current overlays and player crop.
- For a 1920 × 1080 client film, start with x 84–1836 and y 140–960; adapt to titles, captions, logos and the viewing context.
- Treat those coordinates as starting guides, not fixed safe-area guarantees. Check both mobile legibility and the final crop.
- Prefer a recognizable building case with coherent systems over generic boxes when teaching BIM workflows.
- Keep a project-specific honesty footer legible without crowding captions or claiming that a disclaimer substitutes for accurate content.

## Script and timing

- Give each beat a stable ID and separate `spoken` and `caption` strings; expand awkward acronyms and numbers in speech while retaining correct screen notation.
- Use one clear idea per beat and align its animation with the actual narration timing.
- Open a short reel with a concrete hook within its first few seconds. End with the brand line and enough reading time for the end card when BIMja is the presenting brand.
- Estimate a short-reel word budget before synthesis, then measure the generated speech. Shorten the script instead of forcing unnaturally fast playback.
- Record per-line start/end times in a timing manifest. Recalculate picture cuts, captions and music cues when narration changes.
- Base total frame count on the agreed duration and rational FPS. Never apply the old 1,800-frame rule to every film.
- Allow natural pauses between ideas and speaker turns; determine gaps from the performance and scene purpose.
- Leave adequate time for definitions: use approximately 2.5 seconds of clearly visible text as an initial minimum, then increase it for reading complexity.
- Show exact units, quantities and technical terms in captions. Do not hide uncertainty by simplifying the spoken claim beyond its source.

## Voice and pronunciation

- Follow the user's current request and accepted voice choices, including a soft female narrator where selected. Do not impose a universal male narrator.
- Use local TTS, a connected speech service or supplied narration according to available tools, permissions and the privacy requirements of the material.
- Offer a small representative sample when a voice choice is unresolved; continue other production work while a non-blocking choice is pending.
- Keep character voices consistent across lines and episodes. Treat earlier Kokoro speaker numbers and blends as historical recipes, not stable IDs across model packs.
- Verify the chosen model's current speaker map, sample rate and lexicon configuration before synthesis.
- For Kokoro/sherpa-onnx, inspect required lexicon and pronunciation resources; put custom entries in a project-specific file using that model's phoneme inventory.
- Test “BIMja,” “agentic,” project names, acronyms and unit phrases in context. Use pronunciation-friendly text only in the spoken field.
- Generate manageable line/beat clips, retain original stems, detect empty or silent output, and trim without cutting consonants or breaths unnaturally.
- Check TTS warnings, omitted/out-of-vocabulary words, clipping, duration and channel layout.
- Compare transcription of the final mix and isolated narration against the script. Review names, numbers, units, negations and technical terms individually.
- Use transcription similarity as a screening signal, never an acceptance gate by itself. ASR can add or omit words that are present in audio.
- Inspect audio directly when the available tools allow it. If only transcripts and signal metrics were checked, say so; do not claim a listening review.
- Use voice cloning only when supported, appropriate permissions are established and the selected service's rules permit it. Preserve required provenance and watermarks.
- Keep a tested original-voice fallback for regenerated character lines. Do not make Chatterbox or any particular cloning tool a mandatory dependency.

## Music and mix

- Use a licensed supplied track, permitted generated music, or locally synthesized score; retain source/licence information.
- Fit the score to the scene: restrained pads for formal films, modest pulse for process sequences, and purposeful impacts or risers at transitions.
- Tie procedural music randomness to a recorded seed. Store music and speech as separate stems so revisions remain controllable.
- Duck music under speech using measured levels and inspection; a fixed gain ratio is not a universal mixing standard.
- Avoid clipping and abrupt edits. Use fades and room/site ambience where they serve the story without masking technical dialogue.
- Select loudness and true-peak targets for the delivery platform, measure the result, and record the applied values.
- Give a music-only variant its own mix and pacing; do not merely turn up the same bed without reviewing the picture.

## Deterministic standalone graphics

- Build explanatory overlays or illustrative animation as a separate scene, with an explicit frame-index/timeline entry point such as `setTime(t)`.
- Derive time from the frame index and rational frame rate: `t = frameIndex × fpsDenominator / fpsNumerator`.
- Compute state from that time and recorded inputs; avoid wall-clock timers, incremental animation state and unseeded randomness.
- Wait for known font/image/local-asset readiness before rendering. Fail clearly on missing required assets instead of racing an arbitrary delay.
- Keep caption, label and definition layers separate from glow, particles and background graphics.
- Do not inject this animation loop, a different Three.js version or replacement materials into the BIMja viewer.
- Use filled surfaces plus readable edges for illustrative models; inspect depth ordering, camera orientation, transparency and occlusion from every important shot.
- Split long illustrative primitives where needed for stable painter sorting. Treat this lightweight drawing technique as illustration, not accurate BIM geometry inspection.
- Keep roof lift, cutaways and transparency tied to scene time. Label altered/illustrative views when they could imply construction conditions.
- Position labels from projected anchors, choose side columns sensibly, and avoid leaders crossing entire scenes unnecessarily.
- Check label/label overlap, anchors hidden by labels, clipping, safe-area violations and definition dwell time across the timeline.
- Inspect transitions and camera extrema in addition to regular sampling; fixed sampling alone can miss a brief overlap.
- Keep all renderer/seed/font/asset inputs with the project so the same composition can be regenerated.

## Live platform demonstrations

- Read [live-rendering.md](live-rendering.md) before recording and use supported commands/capture routes discovered from the actual platform.
- The old direct `__bimjaViewer` recipe was located in the installed BIMja skill's “Recording the 3D view for video” guidance; treat it as unsupported debugging, not the production recipe.
- Preserve stable element IDs, camera, visibility, section and project revision evidence when creating the capture plan.
- Show genuine agent roles and actions only when supported by the actual session/log. Do not animate fabricated command counts as evidence.
- Give each scene a purposeful shot: establishing context, foundation/detail view, section, time sequence and concluding view as relevant to the project.
- Capture approved material appearance through the platform workflow; consult [material-fidelity.md](material-fidelity.md) before suggesting any finish changes.
- Keep overlays outside the platform scene so they cannot mutate model state or bypass material policy.
- Use raster preview for interactive timelines. Follow the immutable-frame workflow for final quality renders.
- Do not halve canonical render effort by blending odd frames. If interpolation is used for a preview derivative, label it and retain the actual source frames.
- Crossfade drawing images with restrained motion; preserve sheet identity, issue status and readable evidence. Do not claim checks absent from the source drawings.
- Record approximate site/context and missing inputs explicitly. Present the real limitation before implying a completed platform feature.

## Landscape client films

- Follow the client's supplied brand and scope. Show BIMja/software/agents only when requested or relevant to the commissioned narrative.
- Extract logos from authorized originals without redesigning them. Use verified artwork variants or a neutral background if extraction quality is insufficient.
- Source client facts from approved profiles/project material and verify dates and counts; paraphrase instead of copying extensive project text.
- Present execution-focused outputs and design questions in professional language; avoid hype or fabricated reactions.
- Use licensed project renders at a scale that preserves quality. Frame low-resolution images instead of stretching them to full bleed.
- Keep real 3D footage, external renders, drawings and illustrative diagrams visibly attributable to their correct sources.
- Build standalone 3D animation only when needed, using compatible tested dependencies; do not import a historical library version blindly.
- Review captions, chapter labels, brand bars and projected leaders in the final 16:9 composition.

## Animated story episodes

- Plan a concrete cold-open problem, character stakes and causal beat progression before creating shots.
- Let dialogue and visible consequences teach technical concepts; use narration sparingly as a bridge rather than a lecture.
- For “Becoming BIMja,” retain established characters where relevant: BIMja, Elena Hart, Marcus Reid and Frank Doyle.
- Keep BIMja as the brand/hero name; supporting characters may retain their own names. Respect a new user brief that changes the cast.
- Use a recurring comic thread, quiet reaction beat and later payoff only when they serve the episode.
- Keep any learning progression accurate: visualization, sequencing, coordinated information and agentic workflows are distinct capabilities, not automatic maturity claims.
- Show human approval where the actual workflow requires it; do not claim that every read-only or routine decision needs approval.
- Key shots to dialogue IDs and timing anchors so voice revisions update the edit coherently.
- Vary wide shots, close-ups, reactions and inserts. Keep screen direction consistent, gestures purposeful and the active speaker clear.
- Use per-character stems for optional lip-sync and EQ. Treat RMS mouth opening as a stylized approximation, not phoneme-accurate lip-sync.
- Use measured/cached effects where helpful; benchmark the actual scene rather than quoting historical render speeds.
- Segment long renders into resumable jobs, inspect segment boundaries and preserve frame identity across concatenation.
- Retain separate dialogue, music, effects and captions so corrections can be targeted.

## Music-only and teaser variants

- Remove narration captions when making a music-only version, while retaining useful titles, callouts and approved data labels unless requested otherwise.
- Re-render a burned-in caption layer when removing it; remuxing audio does not remove pixels.
- Adapt shot duration and text reading time to the absence of narration.
- Create teaser crops from approved source frames or the verified master; review cut-off faces, labels, drawings and essential context.
- Use platform-appropriate end cards and accurate calls to action. Do not say an episode is live before verifying publication.
- Prepare upload-ready derivatives when requested; publish or schedule only with applicable user authorization.

## Render, inspect and deliver

- Create fresh job/output directories; preserve source assets and previous approved outputs instead of clearing broad file globs.
- Capture representative stills before a costly render and inspect a contact sheet using available image tools.
- Record page/render errors, incomplete assets and failed frames. Fix the cause before producing the full sequence.
- Set render parallelism from measured CPU/GPU/memory capacity; do not launch one heavyweight process per core automatically.
- Keep work resumable and report progress without long blocking waits. Do not finish the turn while required output exists only in an unpersisted background job.
- Retain canonical frames and manifest according to [render-contracts.md](render-contracts.md); derive codecs and file-size variants from actual supported encoders and delivery constraints.
- Verify contiguous frame indices, image dimensions, expected count, hashes and timing. Count alone cannot detect duplicated or substituted frames.
- Inspect the final encoded file with media probing for dimensions, FPS, duration, audio presence and decoder errors.
- Extract contact sheets from the encoded output, review every scene and transition, and check black/empty frames, seams, captions and labels.
- Compare final speech against the approved script and record any unresolved pronunciation or listening-review limitation.
- Deliver the requested media plus relevant captions/manifests/sources, with a concise account of checks actually performed.
- State which visuals are live capture, external rendering or illustration, and which facts/figures remain assumed or unverified.
- Keep completed work accessible using the current environment's required saving workflow; do not rely on old upload-size assumptions.
- Never report a test, actual render, platform change, human approval or publication that did not occur.
