# Rear haptic placement for the 4-inch R4 Pocket

[Three views of the candidate placement](review/LAB-40-KOTL-placement-review-r1.jpg)

The rear-left motor center sits 13.0 mm from the left edge and 13.9 mm from the bottom, aligned with the outer keypad column. The standard Dunes cartridge and V4 data dock are shown. The two inward-facing solder lands illustrate a proposed termination for trimmed factory leads. They require a footprint, driver selection and routing before assembly.

The KOTL C0820B006F has an 8 mm body. The drawing gives a nominal installed stack of 2.45 mm including the mounting tape and face pad. The fit check bounds the body, trimmed leads and two solder lands together at a maximum height of 2.55 mm. [Manufacturer drawing, page 9](references/KOTL-C0820B006F-manufacturer-r1.pdf) · [Manufacturer PDF](https://www.vybronics.com/wp-content/uploads/datasheet-files/Vybronics-VC0820B006F-datasheet.pdf) · [JLC listing](https://jlcpcb.com/partdetail/KOTL-C0820B006F/C2894728)

The modeled motor assembly clears both dock bodies by 2.05 mm during a straight insertion with up to 0.4 mm of lateral float. The same assembly clears the standard and slim Dunes packs by 2.05 mm. A mirrored right-side assembly would come within 0.31 mm of R916's footprint bounds and 3.38 mm of the antenna footprint bounds. Those distances describe geometry. RF performance, vibration in hand, tilted insertion and manufactured tolerances need physical tests. [Fit measurements](validation/clearances-r1.json)

## Rebuild

Use the active R4 host GLB and geometry extraction from the existing camera/post review workflow, with the V4 dock body and its mechanical generator's strip and contact leaf meshes. The two scripts take these inputs as positional arguments. Run the checks with manifold3d, NumPy, trimesh and Shapely. Render using Blender and assemble the sheet using Pillow.

```text
python check-r1.py REPO V4_DOCK_STL V4_CONTACT_MESH_DIR OUTPUT_JSON
blender --background --python render-r1.py -- REPO R4_NATIVE_EXPORT V4_DOCK_STL V4_CONTACT_MESH_DIR REVIEW_DIR
python compose-r1.py REVIEW_DIR
```
