# Render contracts and evidence

## Contents

- Status and ownership
- Snapshot shape
- Hashing and reproducibility
- Canonical sequence manifest
- Encoded deliveries

## Status and ownership

The interfaces below carry the supplied engineering report into Reel Studio's workflow. They are an adapter specification, not an assertion that current BIMja exports these objects. Discover the actual host schema. Use a documented translation when the build differs, and retain that adapter version. Do not invent successful commands to populate a manifest.

Keep the semantic model upstream of every renderer. A renderer consumes a frozen snapshot and produces imagery; it cannot rewrite engineering data. Record drawing issue status and model exchange version independently of project revision and rendering version.

## Snapshot shape

Use this TypeScript outline when implementing or reviewing a renderer adapter. It is not executable validation code.

```ts
type Hash = `sha256:${string}`;
type StableId = string;
type Engine = 'webgl-reference' | 'webgpu-raster' |
              'webgpu-path' | 'blender-cycles';

interface AssetRef {
  hash: Hash;
  mime: string;
  bytes: number;
  source: { kind: 'local-import'; name: string } |
          { kind: 'generated'; generator: string } |
          { kind: 'explicit-download'; url: string };
  licence?: { spdx?: string; attribution?: string; sourceUrl?: string };
}

interface EngineeringMaterialRef {
  id: string;
  source: 'bimja' | 'ifc' | 'revit';
  sourceId?: string;
  protected: true;
  properties: Record<string, unknown>;
}

interface SurfaceBinding {
  elementId: StableId;
  faceScope: { kind: 'whole-element' } |
             { kind: 'semantic'; face: string } |
             { kind: 'primitive'; primitive: number } |
             { kind: 'ifc-map'; entityId: number; faceIndices?: number[] };
  appearanceMaterialId?: string;
  uv: {
    source: 'ifc-explicit' | 'gltf' | 'generated-planar' |
            'generated-box' | 'none';
    texCoordSet?: number;
    transform?: number[];
  };
  provenance: {
    sourceFileHash?: Hash;
    sourceElementId?: string;
    extractor: string;
    extractorVersion: string;
    confidence: 'exact' | 'derived' | 'fallback';
  };
}

interface RenderSceneSnapshot {
  schema: 'bimja-render-snapshot@1';
  projectRevision: number | string;
  snapshotHash: Hash;
  coordinateSystem: { unit: string; upAxis: string; handedness: string };
  elements: Array<{
    id: StableId;
    geometryHash: Hash;
    transform: number[];
    visible: boolean;
    engineeringMaterials: EngineeringMaterialRef[];
    surfaces: SurfaceBinding[];
  }>;
  camera: Record<string, unknown>;
  clippingPlanes: Array<Record<string, unknown>>;
  appearanceMaterials: Array<Record<string, unknown>>;
  lighting: Record<string, unknown>;
  colorManagement: Record<string, unknown>;
  timelineTime?: string;
  seed: number;
  assets: AssetRef[];
}

interface RenderJob {
  id: string;
  snapshotHash: Hash;
  engine: Engine;
  rendererVersion: string;
  width: number;
  height: number;
  samples?: number;
  seed: number;
  frameIndex?: number;
  qualityProfile: 'preview' | 'balanced' | 'final';
}
```

Define the camera fields explicitly in the implemented schema: projection type, world/view/projection matrices or equivalent parameters, near/far, target and orthographic extents/FOV as applicable. Define transform matrix layout, UV affine layout, clipping-plane conventions, color space, exposure, tone mapping, transparency and lighting/environment hashes. The outline's `unknown` records are extension points, not permission to omit render-affecting inputs.

Resolve geometry hashes through an immutable local geometry store with an ID/material/primitive sidecar. Preserve federation namespaces and units. Freeze or copy the complete snapshot; merely freezing its outer JavaScript object does not freeze nested arrays, geometry buffers or textures.

## Hashing and reproducibility

Use SHA-256 over an agreed, versioned canonical serialization. Specify object-key order and numerical representation; reject NaN/infinities. Preserve semantic array ordering; do not sort topology/UV arrays. For byte assets, hash original bytes. Keep the canonical serializer/version in evidence. Exclude the self-referential `snapshotHash` field and wall-clock creation timestamp from the hashed payload. Include every render-affecting input, including exact local asset hashes.

For standalone HTML illustration, hash the HTML/script, local fonts/assets, timeline, frame time, dimensions and seed. Identify this as `deterministic-html`, not a BIM model snapshot. For ordinary live recordings, record the real source/time/engine and the limit that deterministic per-frame inputs were not captured; do not mint artificial snapshot evidence.

Identical inputs are the reproducibility contract. Exact output hashes are useful on a fixed tested runner; different GPU/driver/denoiser combinations require a declared numeric/perceptual tolerance. Record any stochastic or nondeterministic stage. Do not retroactively claim deterministic rendering from matching file names or a manifest alone.

## Canonical sequence manifest

Store a PNG sequence plus `render-manifest.json`. Retain these when encoding fails. Number frames from zero without gaps, for example `frames/frame_000000.png`. Use a fresh directory for each job; never mix stale frames with a rerender.

The bundled evidence helper expects:

| Field | Meaning |
| --- | --- |
| `schema` | Exactly `bimja-render-manifest@1`. |
| `sourceRevision` | Actual model/project revision string or integer; for illustration, the immutable storyboard/timeline revision. |
| `sourceGitSha` | Full verified source commit, or `null` with nonempty `provenanceLimitations`. Never a guessed short merge marker. |
| `contentKind` | `bimja-model`, `offline-model`, `illustrative-graphics` or `mixed`. |
| `renderer`, `rendererVersion` | Actual engine from the job; the helper also accepts `deterministic-html`. Record an exact build/version identifier. |
| `width`, `height`, `seed` | Positive integer dimensions and integer seed. |
| `fps`, `frameCount` | Positive finite frame rate and positive number of canonical frames. For fractional rates, also record `fpsNumerator` and `fpsDenominator`; use their ratio for `fps`. |
| `samples` | Required positive sample count for `webgpu-path` and `blender-cycles`. |
| `frames` | Ordered entries with `index`, relative local `image`, `sha256` and `snapshotHash`. Both hashes use `sha256:` followed by 64 hexadecimal characters. |

Also retain job ID, source file hashes, dependency versions, per-frame timeline/presentation time, camera/snapshot location or hash resolver, device/OS/browser, quality profile, settings, assets/licences, denoiser, color management, scope limitations and completion/failure state. Preserve uncompleted jobs separately from a valid completed manifest. Different actual renderer versions/settings require separate segments or jobs with a composition ledger; a single renderer label must not conceal a switch.

Make each snapshot available for input verification through a safe local file or the immutable project store. `snapshotHash` alone is a recorded claim until its source bytes are recomputed. Keep private source data private; deliver only the evidence the audience is authorized to receive.

### Verify files without claiming more than they establish

Run:

```bash
python3 <skill-dir>/scripts/verify_render_manifest.py <job-dir>/render-manifest.json
```

Use `--root <job-dir>` only when the manifest is stored outside its frame root. The script reads local files and performs no downloads. It checks required fields, contiguous frame indices/count, unique resolved image paths, safe paths, file hashes, PNG structure/dimensions and optional fractional-FPS consistency. Identical held frames are valid when saved as separate files. It outputs JSON and returns a nonzero exit code for invalid evidence. Missing repository provenance is a warning, not a fabricated SHA. Read the helper's `verificationScope`: it does not verify actual rendering, source-model correctness, approved materials, visual quality or cross-device reproducibility.

The helper limits each image to 100,000,000 decoded pixels before opening it with Pillow. Use `--max-pixels <positive-count>` only for a deliberately sized job; this validation ceiling does not establish GPU capacity. Pillow's own safety limit may be stricter. If Pillow is unavailable, the helper reports that it checked PNG structure/CRCs but did not decode pixels.

Keep meaningful negative tests alongside the helper. Run `python3 -m unittest discover -s <skill-dir>/tests -p 'test_*.py'` after changing it. Test outputs belong in temporary directories, not the installed skill.

## Encoded deliveries

Probe `VideoEncoder.isConfigSupported()` for the exact codec, dimensions, frame rate and bitrate when using WebCodecs. Encode and mux a smoke segment before promising an MP4/WebM route; encoder support alone does not prove a suitable muxer or audio route exists. In a local pipeline, inspect available FFmpeg encoders and verify an actual output. Record encoder/muxer versions and settings.

After encoding, reopen the final file, probe dimensions/count/fps/duration/audio, inspect frames around action cues and cuts, and compare against the canonical sequence. Store frame sequences even if the user's delivery choice is only MP4. Generate a smaller sharing derivative only for a measured delivery limit; do not assume a universal attachment cap.

Primary API reference: [VideoEncoder configuration support](https://developer.mozilla.org/en-US/docs/Web/API/VideoEncoder/isConfigSupported_static). The report supplies the BIMja-specific proposed schema; this skill adds explicit evidence limitations and the file-integrity helper.
