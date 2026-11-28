# LAB Pocket keypad type test

The 4-inch asymmetrical grid can show all 26 uppercase letters and 10 digits one at a time. The live comparison shows the same character on the upright board and with the board turned 90° counterclockwise, screen to the left. In both views the character faces the reader.

I would use docked mode for short status messages, initials and numbers. It gives the glyphs taller proportions, and the diagonal in R has more vertical steps separating it from P. The upright layout gives broad letters such as H and M a generous span. O and 0 deserve a physical trial in either orientation.

## Try it

Open the standalone HTML locally. Type a message or choose a difficult group such as O0Q. Play advances one glyph at a time with a 115 ms dark interval. The arrow buttons allow inspection of a single frame. The lower-output option reduces simulated light level. The atlas shows every glyph. Blind read asks for eight characters in both orientations, mixes their order and reports your own results separately. The controls and data operate offline.

## Bench results in simulation

| Test | Upright | Docked |
|---|---:|---:|
| Unique uppercase and numeric masks | 36 of 36 | 36 of 36 |
| Smallest number of different LED states between two glyphs | 3 (P/R) | 4 (F/P, O/0, S/9) |
| All possible single LED flips correctly matched | 2,448 of 2,448 | 2,448 of 2,448 |
| All possible two-LED flips, unique correct match | 81,966 of 82,008 | 81,972 of 82,008 |
| Two-LED flips, ties / wrong matches | 36 / 6 | 36 / 0 |
| Moderate simulated blur and noise, correct matches | 3,456 of 3,456 | 3,456 of 3,456 |
| Stronger simulated blur and noise, correct matches | 3,450 of 3,456 | 3,456 of 3,456 |

The digital fault check flips one or two LED states and identifies the closest of the 36 known masks. A flip represents a dark emitter where light was expected or an unexpected lit emitter. Counts are exhaustive over every glyph and site. The optical test matches blurred, noisy images to a clean bank of 36 templates at the correct orientation. In the stronger upright run, five substitutions exchanged P and R and one substituted O for 0. The isolated, known-size template task is easier than reading an unfamiliar word in a real room.

Both optical runs use an 82 mm square field and 96 seeded trials per glyph. The moderate run uses 20 × 20 samples, 2.5 mm Gaussian spot sigma, random offsets up to 1.5 mm on each axis and noise sigma of 0.12 relative to a single LED peak. The stronger run uses 12 × 12 samples, 4.3 mm spot sigma, offsets up to 3 mm and noise sigma of 0.32. Per-emitter gain varies from 0.70 to 1.30. These settings describe a synthetic stress test. Actual room illuminance, perceived brightness, viewing distance and human recognition remain unmeasured.

## Geometry and masks

The source R5 mockup provides 20 fixed switch indicators and six interleaved LED columns on each of eight lines. The portrait mapping uses eight horizontal scanlines alternating between eleven and six possible lights. Docked mapping uses eleven horizontal scanlines alternating between eight and four. Each orientation has a fitted alphabet, including a slashed zero. Both use exactly the same 68 physical positions and the same board scale.

The map JSON contains front-view KiCad positions in millimetres. Each glyph lists zero-based indices into that one position array. Positions 0–19 correspond to the twenty key indicators in key order. Positions 20–67 correspond to the six additional columns, left to right on each of the eight lines. Firmware would map these position indices to the final physical LED-chain addresses. The HTML, masks and machine results are simulations of this mockup.
