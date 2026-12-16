# Material fidelity, approvals and local assets

## Keep two distinct meanings of material

Preserve **engineering material** identity and properties from BIMja, IFC or Revit: source ID, specification, grade, density, fire/acoustic rating, classification, quantities and other engineering attributes. Treat these as protected model data.

Represent **appearance** separately: visual material ID, color, texture/hash, roughness, metalness, transparency, UV mapping and the surface/face to which it applies. An attractive glass shader must not replace a specified glazing system, and a concrete texture must not change concrete grade. Do not use material-name spelling or mesh color as engineering identity.

Use stable element IDs and versioned `SurfaceBinding` records from [the contract](render-contracts.md). Keep whole-element, semantic interior/exterior/top/bottom, primitive and explicit IFC-face scopes distinguishable. Save/reopen the native project and exchange file to check that face assignments and engineering references survive. Unsupported fidelity is an exception with affected IDs, not a silent substitute.

## Human approval for agent material changes

An agent-generated appearance change remains a proposal even when generic headless writes, `apply:true`, a runner or a batch script otherwise allow automatic changes. Do not execute a proposed change until an authenticated human approval explicitly references that proposal ID, its exact patch, target IDs and reviewed project revision. An actor string supplied by the caller is not proof of human identity.

The implementation enforcement point is the shared command bus/material domain handler, with authorization propagated through nested scripts, replay, import/update and MCP paths. Inspect the real implementation before relying on this guarantee. If it is absent, this skill can abstain from applying changes and write a suggestion record; it cannot claim the application is secured.

Reject any agent patch that changes protected engineering fields. Human approval of appearance does not authorize an engineering-property change. Engineering changes need the separately authorized design workflow. Detect stale proposals against the current revision/hash and require a newly reviewed patch; do not retry a changed material proposal under an old approval.

Retain an audit record containing:

- Proposal ID, proposer identity, target stable IDs, project revision and timestamp.
- Exact proposed appearance patch, surface scope, rationale and evidence.
- Protected engineering-material hashes before and after; equality for appearance-only operations.
- Human approver identity, approval timestamp and resulting command-log revision.
- Durable proposed/approved/rejected state and rejection reason when given.

Do not delete rejected suggestions or silently resubmit them as fresh approvals. Test UI, attached MCP, headless, runner, direct command, nested script and replay routes, including attempts to spoof the approving actor or mutate protected fields indirectly.

## UVs and per-face provenance

Use explicit source coordinates when present. IFC texture coordinate indices may differ from position indices; preserve seams by the correct vertex/UV combinations rather than copying an array by position. For glTF, retain primitive/material bindings and the appropriate `TEXCOORD_n`. Preserve orientation, scale, repeat/wrap, transforms and the file's coordinate conventions. Apply importer transforms once, with tests.

Record `uv.source` as `ifc-explicit`, `gltf`, `generated-planar`, `generated-box` or `none`. Generated coordinates are **derived**, never source-exact. A missing texture image remains missing even if a color or material name was imported. Preserve source file hash, source element/entity ID, extractor name/version and confidence separately from the appearance result.

The [IFC triangle texture-map definition](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcIndexedTriangleTextureMap.htm) maps texture indices to triangles of a tessellated face set. Verify the actual `web-ifc` version's entity/UV extraction support before claiming ingestion. Explicitly list unsupported polygonal or transform cases with affected elements.

Autodesk's [Revit IFC texture-export note](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Textures-and-material-parameters-do-not-export-to-IFC-from-Revit.html) documents appearance losses for the versions it covers. Check the actual exporter/version and file; never generalize a material metadata export into a lossless visual pipeline. A separately supplied Revit visual-asset package is its own provenance source. Do not reconstruct missing source textures without labelling them as new illustrative appearances.

### Required fidelity fixtures when implementing import/export

These are acceptance requirements, not files bundled with this skill and not assertions that the platform passes them.

| Fixture | Evidence required |
| --- | --- |
| IFC4 triangulated face set with explicit indexed UVs | Correct face/texture indices, orientation and seam preservation; topology checked separately from appearance. |
| IFC4.3 polygonal face set with explicit UVs | Correct polygon boundaries, triangulation correspondence and UV seams, or an explicit unsupported result. |
| IFC texture repeat/transform | Known checkerboard coordinates, orientation and transform application match the source. |
| IFC with no UVs | `none` or user-selected derived mapping; no invented source-UV claim. |
| Native semantic wall finishes | Different interior/exterior/top finishes survive save/load and adapter swap. |
| Genuine Revit-exported IFC with material data and missing texture | Engineering identity retained; absent image/parameters recorded; exact Revit/exporter versions documented. A synthetic approximation cannot close this gate. |
| glTF/GLB with two materials and UV seams | Primitive/material/UV mapping and stable-ID sidecar survive round-trip within an agreed tolerance. |

Verify interior/exterior orientation, handedness, units, normal direction and clipping on actual rendered checkerboards. Structural numeric assertions alone do not prove a visual orientation check passed.

## Content-addressed assets

At render time, resolve only already-local bytes by content hash. IFC, glTF, GLB and material-library files can reference remote images; importing a scene is not consent to fetch them. Configure the loader accordingly and list unresolved assets. Apply the same rule to HDRIs, fonts, videos, denoiser packs and nested asset references.

For an explicitly requested acquisition, record the origin, expected size, licence/attribution and user authorization; download through the authorized route, validate the bytes, compute the hash and import into the local asset store. Renderers then consume the local entry, not the URL. Do not upload source models or texture searches containing project information to external services without applicable authorization.

Before accepting an asset:

1. Normalize the file name and reject absolute paths, traversal, symlink escapes and unsafe archive entries.
2. Check actual format against MIME/extension; limit compressed bytes, decoded dimensions, channels and decompressed size before GPU allocation.
3. Sanitize provenance URLs. Reject embedded credentials; remove sensitive query tokens from recorded provenance. Do not echo secrets in errors or manifests.
4. Record content hash, byte size, MIME, source kind and known licence/attribution. Unknown licensing remains unknown.
5. Deduplicate identical bytes and ensure fallback materials are explicit, labelled and consistent with the approved appearance state.

For a privacy acceptance test, warm the required app/engine code, then open/render the fixture under a network observer with remote resolution denied. Observe zero unapproved network requests during model/asset resolution. Test redirects and nested texture references. A recorded intention to be local is not evidence that the loader avoided network access.
