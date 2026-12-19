# Planetary Overwatch: Steps 101–110 preview test plan

This preview applies the lab's prior [GUI design research](https://github.com/SouthPaw302/PossiblyEngine/blob/main/docs/GUI_DESIGN.md)
and [original conversation](https://chatgpt.com/c/6b1c979a-e524-83ea-9bd2-f5c6aa266ad5?messageId=4de2e772-35cb-4987-bc81-ee77c9836c1b);
neither establishes completed human usability testing. We are testing design hypotheses, not claiming a validated UI.

- Keep the scene immediately after the current mode and named destinations. The task-specific controls follow it; guide and local station do not push it off the first screen.
- Use visible mode/destination state, stable wording, and on-demand evidence at the point of use. Detailed methods and research remain in Science Lab.
- Preserve exploration when switching to the weather player. Start playback only on demand, label the archive, and leave it paused when hidden. Real aerial photos, roads, elevation, and generated film are separate.
- Keyboard and mobile gates cover focus, controls reachable without pointer, 44px action targets, no horizontal overflow at 360px, reduced motion, stable scene return, and browser rendering.

## Owner test, without instructions
1. Open the preview and find Weather. Play the sequence and say when it was captured. Is this today's weather?
2. Return to Explore, choose Asheville, and find the map or film. Say which is an aerial photo and which is a rendering.
3. Ask the Field Guide about star distance. Try its local model, then find the evidence behind the answer.
4. Open Science Lab, show one result on Earth, and confirm the chart matches the globe. Return to the main view.
5. Repeat once by keyboard or on a phone. Log any wrong turn, unclear term, missing focus, unexpectedly moving control, and approximate time.

Later human validation: run these tasks with five representative novices without coaching.
Initial target: four out of five finish each task unassisted. Record completion,
time, errors, comprehension and confidence. This is a directional product gate,
not a statistical or WCAG conformance claim.

## Review film
The web clip is a 640×360 H.264/AAC derivative of the checksum-verified GodRender
workprint in [EarthObservatory Actions run 50457619359](https://github.com/SouthPaw302/EarthObservatory/actions/runs/50457619359/artifacts/17297398026).
Source SHA-256 `c8a0dda83685ba9e40016ac204ac2442467413455d2b04a6ef339b7d82bf5097`.
Web version SHA-256 `934034b54c64b9395bd6f86e93cba0a596da9629e9d0ee50f670697b8b3c2c5c`.
Picture: GodRender + SRTM terrain; score: ACE-Step; narration: Qwen3-TTS. Movie and captions do not autoplay.
