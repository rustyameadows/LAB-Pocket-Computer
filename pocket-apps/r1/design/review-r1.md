# Pocket screen review · r1

The first clock capture had 240 distinct pixels per axis, visible stair steps on the hands and a five-by-seven uppercase font. At 720 × 720 each source pixel occupied nine panel pixels. Enlarging that image left most of the panel’s detail unused. The revised clock and notification reader in the comparison below are captured from the running app at the same physical size. [Full-resolution comparison](LAB-Pocket-review-comparison-r1.png)

## What changed in the screens

| Screen | Revision visible in the capture |
|---|---|
| Clock | A paper-white dial uses native curves, a fine seconds hand and stronger hour marks. A separate acid-yellow column holds the day, date and time. The digital face uses a full-width yellow time field. |
| Weather and battery | Current weather pairs a large temperature with a condition symbol. A dark strip groups the three secondary readings. The forecast uses labelled low/high ranges. Battery pairs an absolute charge reading with 50 meter divisions and a separate, labelled history axis. |
| Notifications and Comms | Mixed-case text wraps using measured glyph widths. The notice title has its own weight and clearance for descending letters. A scroll indicator retains access to the rest of long bodies. |
| Camera | The viewfinder fits the sensor’s complete grayscale frame. The playground target contains a Siemens star, line pairs and gray steps for judging the available detail. Guides and shutter feedback draw over the image at panel resolution. |
| Utilities and games | The stopwatch aligns seconds and hundredths on one baseline. Calculator aligns the operator keys in a dark column. Games keep the playfield dark for tracking movement and use a light surround for controls and scores. |
| Playground | Select either physical panel, then choose **1:1** to inspect the screen at its actual pixel size. The sidebar groups apps by function. The first real-pointer test caught a duplicate press, which was corrected and retested. |

## Rendering and verification

Every production screen uses native RGB565 surfaces. The 240-unit grid sets placement. Glyph curves have separately generated 480- and 720-panel masks with sixteen levels of edge coverage blended against the actual background. Dial ticks, arcs, plot traces and hardware diagrams are rasterized at the selected panel size. The app draws into a full physical framebuffer or a strip of physical rows when RAM is limited.

The desktop and Unix MicroPython renderers replayed 26 app states at each panel size. All 52 paired framebuffers matched byte for byte. The device tests also compared full-frame output with two strip heights at both sizes, for both source and bytecode packages. [Native frame hashes](pixel-checks-r1.json) · [Device verification](device-native-r1.json)

The screenshots cover all twelve apps, alternate clock faces, selected and held keys, running games, camera review, message detail, countdown and disconnected services. The gallery lets you inspect and save an individual PNG. The GTK capture includes the playground controls around the running Weather app. [Open the screen gallery](LAB-Pocket-screen-gallery-r1.html) · [View the native playground](LAB-Pocket-playground-r1.png)

Physical-panel viewing conditions, display transfer time and camera throughput still need measurement on an assembled Pocket. [Board guide](../BOARD-r1.md)

![Twelve Pocket apps](LAB-Pocket-suite-contact-r1.png)
