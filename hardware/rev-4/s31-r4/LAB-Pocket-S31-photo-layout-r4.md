# LAB Pocket S31 · R4 keypad layout

[3.4-inch KiCad project](34/LAB-Pocket-S31-34-r4.kicad_pro) · [4-inch KiCad project](40/LAB-Pocket-S31-40-r4.kicad_pro) · [Photograph gallery](renders/LAB-Pocket-photo-gallery-r4.html)

The twenty 100 nF KEMET C0402C104K8RACTU capacitors, C21 through C40, now sit beneath the lower portion of each display. The 3.4-inch board fits four columns of five on the left. The 4-inch board fits three columns on the left and one on the right. All 380 footprints retain their R3 electrical assignments. These twenty capacitors are the only placement changes. The tactile switches and SK6805 key LEDs retain the R3 positions. The twenty keypad isolation diodes are already on the rear beside the battery.

Each capacitor remains between LED_5V_SW and ground. Relocation removes the local bypass at each key pixel. The next routing pass needs a low-impedance 5 V supply and return to the keypad. Measure the voltage at the first and farthest pixel during simultaneous brightness transitions and check for resets and data errors. Both variants pass KiCad ERC and placement DRC with zero schematic parity differences. Full board routing and hardware testing are pending.

## Photographs

The gallery provides seven matched views of each board with the display installed and removed. Each pair uses the same camera, scale and lighting. The removed state detaches the complete display and its ribbon. The camera ribbon, both speakers, GPS and bonded Jauch pack are present in both states. Select a photograph to open the full-resolution JPEG.

[3.4-inch Blender scene](blender/LAB-Pocket-S31-34-r4.blend) · [4-inch Blender scene](blender/LAB-Pocket-S31-40-r4.blend)

The board, lands, legends and standard component meshes come from each saved PCB. The screens follow their individual glass and active-area drawings. The panel underside is modeled 3.15 mm above the front PCB surface. The camera fold, panel spacing, finishes, light colors, and missing package bodies are visual approximations. The screen artwork is the project's color-synth demonstration. The scenes include the earlier dimensioned Jauch pack and speaker models and have their textures packed.

## Regeneration

Run the relocation script using system KiCad Python and the R3 study. The destination needs the R3 libraries and datasheets plus the panel data copied to source/panel-envelopes-r4.json. Export the two boards to GLB one at a time using absolute 0 × 0 mm origin, substituted models, placed parts, lands, traces, silkscreen and solder mask. Use the geometry exporter for the socket and flex coordinates. The scene builder takes the R4 study folder, scratch folder, R2-v9b mechanical Blender scene, and panel code. The renderer takes a saved R4 scene, output directory and panel code. Its optional --oidn argument accepts Intel’s oidnDenoise executable for Blender builds without native denoising.
