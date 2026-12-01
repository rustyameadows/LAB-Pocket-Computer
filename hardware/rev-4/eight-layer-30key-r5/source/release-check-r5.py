"""Build the JLC files from native KiCad exports and cross-check the R5 handoff.
Usage: python3 release-check-r5.py GERBER_DIRECTORY NATIVE_POS_CSV XML_NETLIST
Place this script in the revision's source directory. Requires KiCad 10 pcbnew.
"""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile
import pcbnew as k

k.SwigPyIterator.next = k.SwigPyIterator.__next__
root = Path(__file__).resolve().parents[1]
plots, pos, netlist = map(Path, sys.argv[1:])
layout = root / "layout"
pcb = next(layout.glob("*.kicad_pcb"))
board = k.LoadBoard(str(pcb))
validation = root / "validation"
assembly = root / "assembly"
tree = ET.parse(netlist)

def read_csv(path):
    with path.open(newline="") as src:
        return list(csv.DictReader(src))

def write_csv(path, columns, rows):
    with path.open("w", newline="") as dst:
        writer = csv.writer(dst)
        writer.writerow(columns)
        writer.writerows(rows)

def mm(point):
    return (round(point.x / 1e6, 5), round(point.y / 1e6, 5))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def sortref(reference):
    return re.split(r"(?=\d+$)", reference, maxsplit=1)[0], int(re.search(r"\d+$", reference)[0])

drc = json.loads((validation / "DRC-r5.json").read_text())
assert not any(drc[key] for key in ("violations", "unconnected_items", "schematic_parity"))
erc = json.loads((validation / "ERC-r5.json").read_text())
assert not any(sheet["violations"] for sheet in erc["sheets"])
assert not json.loads(pcb.with_suffix(".kicad_pro").read_text())["board"]["design_settings"]["drc_exclusions"]
assert board.GetCopperLayerCount() == 8
fps = {f.GetReference(): f for f in board.GetFootprints()}
machine = set()
manual = {}
groups = defaultdict(list)
docs = set()
skus = {r["Design MPN"]: r for r in read_csv(assembly / "JLC-public-stock-2026-12-01-r5.csv")}
for ref, f in fps.items():
    if f.IsDNP() or f.IsExcludedFromBOM():
        continue
    mpn = f.GetFieldText("MPN")
    source = f.GetFieldText("Datasheet")
    data = Path(source.replace("${KIPRJMOD}", str(layout))).resolve()
    assert data.is_file() and data.open("rb").read(4) == b"%PDF", (ref, data)
    docs.add(data)
    fp = str(f.GetFPID().GetLibItemName())
    if ref in {"LS1", "LS2", "M961"}:
        manual[ref] = (mpn, fp, f.GetFieldsText().get("LCSC") or {"LS1":"C3311089","LS2":"C3311089","M961":"C2894728"}[ref], source)
        continue
    assert mpn in skus and re.fullmatch(r"C\d+", skus[mpn]["JLC ID"]), (ref, mpn)
    machine.add(ref)
    groups[(mpn, fp, skus[mpn]["JLC ID"])].append(ref)
assert len(machine) == 449 and len(manual) == 3 and len(groups) == 103, (len(machine),len(manual),len(groups))
assert {n for n, _, _ in groups} == set(skus)
for (mpn, fp, sku), refs in groups.items():
    assert len(refs) == int(skus[mpn]["Per board"])
write_csv(assembly / "LAB-40-30key-JLC-BOM-r5.csv",
          ["Comment", "Designator", "Footprint", "LCSC Part #"],
          ((mpn, ",".join(sorted(refs, key=sortref)), fp, sku) for (mpn, fp, sku), refs in sorted(groups.items())))
write_csv(assembly / "LAB-40-30key-hand-fit-r5.csv",
          ["Designator", "Manufacturer part number", "Footprint", "LCSC Part #", "Datasheet"],
          ((ref, *values) for ref, values in sorted(manual.items())))
centroids = [r for r in read_csv(pos) if r["Ref"] in machine]
assert len(centroids) == len(machine) and {r["Ref"] for r in centroids} == machine
for row in centroids:
    f = fps[row["Ref"]]
    x, y = mm(f.GetPosition())
    assert abs(float(row["PosX"])-x) < .00002 and abs(float(row["PosY"])+y) < .00002
    assert row["Side"] == ("top" if f.GetLayer() == k.F_Cu else "bottom")
write_csv(assembly / "LAB-40-30key-JLC-CPL-r5.csv",
          ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"],
          ((r["Ref"], r["PosX"], r["PosY"], r["Side"].title(), r["Rot"]) for r in centroids))

drawing = json.loads((root.parent / "main-40-solid-posts-r4/print/6x5-front-fit-r1/geometry-r1.json").read_text())
outline = k.SHAPE_POLY_SET()
assert board.GetBoardPolygonOutlines(outline, False)
size = outline.BBox()
left, top = mm(size.GetOrigin())
right, bottom = mm(size.GetEnd())
for i, (x, y) in enumerate(drawing["centers_xy_from_front_lower_left_mm"], 1):
    sx, sy = mm(fps[f"SW{i if i <= 20 else i + 1}"].GetPosition())
    assert abs(sx - left - x) < .015 and abs(bottom - sy - y) < .015, (i, sx, sy)
assert all(f"LED{i}" in machine for i in range(1, 43))
dock = fps["J951"]
contact_millimeters = {}
for p in dock.Pads():
    x,y = mm(p.GetPosition())
    contact_millimeters[p.GetNumber()] = [p.GetNetname(),round(x - 101,3),round(192 - y,3)]
assert contact_millimeters == {"1":["GND",-13.5,5.0],"2":["DOCK_DM",-2.55,4.125],"3":["DOCK_DP",2.55,4.125],"4":["DOCK_5V",13.5,5.0]}
assert mm(fps["M961"].GetPosition()) == (128.,178.1)
assert fps["M961"].GetLayer() == k.B_Cu
tracks = list(board.GetTracks())
vias = [t for t in tracks if isinstance(t,k.PCB_VIA)]
conductors = [t for t in tracks if not isinstance(t,k.PCB_VIA)]
assert all(via.GetViaType() == k.VIATYPE_THROUGH for via in vias)
ref_layers = {k.F_Cu:[k.In1_Cu],k.In2_Cu:[k.In1_Cu,k.In3_Cu],k.In5_Cu:[k.In6_Cu],k.B_Cu:[k.In6_Cu]}
return_samples = defaultdict(lambda:[0.,0.])
for t in conductors:
    net = t.GetNetname()
    if net not in {"USB_D_P","USB_D_N","NATIVE_DP","NATIVE_DM","DOCK_DP","DOCK_DM","RF_FEED_50R"}:
        continue
    layer = t.GetLayer()
    for ref in ref_layers.get(layer,[]):
        zones = [z for z in board.Zones() if z.GetNetname()=="GND" and not z.GetIsRuleArea() and z.IsOnLayer(ref)]
        a,z = t.GetStart(),t.GetEnd()
        length = t.GetLength()/1e6
        steps = max(1, math.ceil(length/.1))
        sampled = return_samples[(net,board.GetLayerName(layer),board.GetLayerName(ref))]
        for i in range(steps):
            f=(i+.5)/steps
            point=k.VECTOR2I(round(a.x*(1-f)+z.x*f),round(a.y*(1-f)+z.y*f))
            sampled[0] += length/steps
            if not any(zone.HitTestFilledArea(ref,point,0) for zone in zones):
                sampled[1] += length/steps

files = sorted(p for p in plots.iterdir() if p.is_file())
assert len(files)==18 and len(list(plots.glob("*.gbr")))==15
functions = []
for p in files:
    text=p.read_text()
    if p.suffix == ".gbr":
        assert text.rstrip().endswith("M02*")
        functions.append(re.search(r"%TF.FileFunction,([^*]+)",text)[1])
    if p.suffix == ".drl":
        assert text.rstrip().endswith("M30") and "METRIC" in text and re.search(r"^X[-\d.]+Y[-\d.]+",text,re.M)
assert {f.split(",")[1] for f in functions if f.startswith("Copper,")}=={f"L{i}" for i in range(1,9)}
assert {p.name.rsplit("-",1)[1] for p in files if p.suffix==".drl"}=={"PTH.drl","NPTH.drl"}
archive=root / "fabrication/LAB-40-30key-dock-haptic-Gerbers-drill-r5.zip"
with ZipFile(archive,"w",ZIP_DEFLATED,compresslevel=9) as dst:
    for p in files:dst.write(p,p.name)
with ZipFile(archive) as dst: assert dst.testzip() is None
shortages=[r["Design MPN"] for r in skus.values() if int(r["Public stock at check"])<int(r["Per board"])]
report={
    "KiCad": k.Version(), "PCB_SHA256":sha(pcb), "Gerber_archive_SHA256":sha(archive),
    "size_mm":[round(right-left,3),round(bottom-top,3)],"layers":8,"footprints":len(fps),
    "schematic_nets":len(tree.findall(".//nets/net")),"segments":len(conductors),"plated_through_vias":len(vias),
    "minimum_track_mm":min(t.GetWidth() for t in conductors)/1e6,"minimum_via_land_mm":min(t.GetWidth(k.F_Cu) for t in vias)/1e6,
    "minimum_via_drill_mm":min(t.GetDrillValue() for t in vias)/1e6,"physical_key_centers_checked":30,"indicator_and_perimeter_LEDs":42,
    "dock_contacts_center_relative_to_bottom_midpoint_mm":contact_millimeters,"machine_placements":len(machine),
    "machine_bom_rows":len(groups),"placements_by_side":dict(Counter(r["Side"] for r in centroids)),
    "hand_fit_board_components":sorted(manual),"local_manufacturer_PDFs":len(docs),"shortages_for_one_board":shortages,
    "return_sampling_maximum_step_mm":.1,"ground_reference_centerline_samples":[
        dict(net=net,layer=layer,reference=ref,total_mm=round(t,3),outside_ground_fill_mm=round(m,3)) for (net,layer,ref),(t,m) in sorted(return_samples.items())],
    "gerber_functions":functions,"archive_members":[p.name for p in files]}
(validation/"release-audit-r5.json").write_text(json.dumps(report,indent=2)+"\n")
print(len(machine),"machine placements,", len(files),"fab files,",len(shortages),"short BOM rows")
