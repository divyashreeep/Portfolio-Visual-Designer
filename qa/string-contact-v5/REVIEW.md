# Finger-wrap curvature refinement

Local implementation and browser review complete. Not committed, pushed or deployed.

## What changed

The stiff turns were concentrated at surface-constrained wrap shoulders. Projecting individual samples onto skin/nails could leave short reversals and tightly pinched joins, even when clearance passed.

The existing ordered cord now uses local arc-length-weighted fairing around those joins. Seated contact samples receive only small, monotonic curvature improvements that preserve their intended finger and clearance band. Residual released shoulders use coupled cubic fillets with matching incoming/outgoing tangents, rather than forcing a corner through a single control point. Every candidate is checked against the evaluated hands and nails.

Only the baked cord centreline/padding data changed. Contact ownership and crossing route remain P → B → E → C → A → D → axle. The source hand animation, model geometry, materials, camera, lighting, timing, typography and hero physics were not edited. Initial preparation before 1.4 seconds and the exact 6.1-second handoff curve were retained.

## Checks

- All 367 hand-animation states checked at the authored 60 Hz, with intended-finger adhesion and finite-width clearance checks at vertices and segment midpoints.
- Exported Three.js transforms checked at 1920 × 1080 and 390 × 844, including mobile minimum cord thickness, release sag and axle-plane correction. No detected segment/mesh intersections or below-radius clearances. The final 41 changed states were rechecked after the browser-discovered release pinch was rounded.
- Minimum centreline clearance: desktop 0.539900 mm; mobile 0.686690 mm. Actual cord radii: desktop 0.420000 mm; mobile 0.615385 mm.
- Turns above 45° across the complete sampled hand section reduced from 662 to 3. The three retained events are in the unchanged preparation at frames 81–83; none remain in the refined 1.4–6.1-second section. Angular measurements exclude edges shorter than 80 microns, whose numerical tangents are ill-conditioned.
- Finger ownership arrays unchanged; axle endpoint error exactly zero; final handoff curve identical. Maximum local sample movement 2.043 mm, concentrated on freed/approaching cord rather than hand motion.
- Browser inspected at the crossed catch, star hold and release, with full playback at normal and half speed and a mobile star-hold check. No browser console errors observed. These visual checks supplement the per-frame geometry audit; they are not a claim that every frame was individually screenshot-reviewed.
- Production build passed. Existing large JavaScript chunk warning remains; no frame-rate benchmark is claimed.

## Files and reproducibility

The untouched V4 curve checkpoint and prior public contact packet are in `before/`. The new curve is `../star-loading-v2/render-curve.json`, compiled into the existing contact packet and `star-render-curve.bin`; matching files are prepared under `public/assets/` for the normal local website.

New preprocessing scripts in `scripts/string-contact-v4/`: `smooth_wraps.py`, `fair_contact.py`, `fillet_release.py`, `validate_smoothed.py`, and `measure_smoothing.mjs`. The compiler records surface revision 5; the finite-width auditor also checks segment intersections and supports rechecking an explicit frame set.

No new runtime loop, simulation, dependency, choreography track or material override was introduced. The original Blender checkpoints, GLBs and production deployment are preserved. Hidden over/under routing remains the existing authored interpretation; this task did not reconstruct the trick or change that topology.

Review: http://127.0.0.1:5178/?inspect=1&time=4.35 — use Play from start or Half speed.
