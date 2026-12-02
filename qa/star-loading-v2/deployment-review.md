# V2 production release review — 2026-12-02

User authorized deployment after seeing the working local V2 preview.

Production now uses the corrected V2 hand/contact packet under the existing `/assets` URLs. The `v2` development query is not required in production. The original yo-yo GLB, hero layout, display system, typography and interactive physics implementation are unchanged.

Verified against the production build served locally on port 5177:

- Assets load, the star hold renders at 4.35 seconds, and the complete authored sequence reaches the approved homepage.
- Final headline and Pull to play cue are present.
- Keyboard grab, upward pull and release remain available after arrival.
- No console errors were captured during this smoke test.
- Production build and whitespace checks pass. Existing bundle-size advisory remains.

Geometry evidence: all 367 authored poses pass cord centreline intersection checks; all 367 sampled rendered cord states pass the finite desktop cord clearance check. Intended-contact adhesion audit has no sampled floating/clipping frames. Hand bone matrices, yo-yo axle trajectory/spin, contact route and release schedule match the pre-contact-fix packet.

This release smoke test does not establish measured GPU frame rate, exhaustive pointer/touch interaction coverage or mobile clearance acceptance. Those remain limitations of the existing review.

Large Blender checkpoints, local tutorial videos, exploratory scripts and raw render sequences remain local and are not part of the deployed website.
