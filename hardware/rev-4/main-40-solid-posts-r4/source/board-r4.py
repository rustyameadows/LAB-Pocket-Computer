"""Derive the closed-bottom post edition from R3 without moving any component."""
from pathlib import Path
import os
import shutil
import sys
import pcbnew as pcb

pcb.SwigPyIterator.next = pcb.SwigPyIterator.__next__
repo, out = [Path(v).resolve() for v in sys.argv[1:]]
root = repo / "hardware/rev-4"
parent = root / "main-40-m2-r3"
old = "LAB-40-M2-r3"
new = "LAB-40-solid-posts-r4"
mpn = "97730256330R"
lib = Path("/usr/share/kicad/footprints/Mounting_Wuerth.pretty")
foot = next(lib.glob("*NoNPTH_97730256330.kicad_mod")).stem
footid = "Mounting_Wuerth:" + foot
drawing = "${KIPRJMOD}/../references/Wurth-97730256330R-v2.pdf"
layout = out / "layout"
refs = ("H41", "H42", "H43", "H901", "H902")
for name in ("LAB-Battery.3dshapes", "LAB-Battery.pretty", "LAB-Locked.pretty", "libraries", "datasheets", "shell-r1.3dshapes"):
    link = out / name
    if not link.is_symlink():
        link.symlink_to(os.path.relpath((parent/name).resolve(), out), target_is_directory=True)
for name in ("Molex-104031-0811-drawing-r1.pdf", "Xunpu-SD-102-drawing-r1.pdf", "Harwin-S7121R-r3.pdf"):
    shutil.copy2(parent/"references"/name, out/"references"/name)
shutil.copy2(root/"battery-cartridge-r7/references/Wurth-97730256330R-v2.pdf", out/"references")
shutil.copytree(parent/"layout/LAB-study-r1.pretty", layout/"LAB-study-r1.pretty", dirs_exist_ok=True)
for src in (parent/"layout").iterdir():
    if src.suffix not in {".kicad_sch", ".kicad_sym", ".kicad_dru", ".kicad_pro"} and src.name not in {"sym-lib-table","fp-lib-table"}:
        continue
    data = src.read_text().replace(old, new).replace("Main 4-inch R3", "Main 4-inch R4")
    data = data.replace("PocketMounts:SMTWE2020MTJ", footid).replace("${KIPRJMOD}/../references/Sinhoo-SMTWE2020MTJ-r3.pdf", drawing)
    data = data.replace("SMTWE2020MTJ", mpn).replace("C2928177", "C20598615").replace("PocketPack-r3", "PocketPack-r4")
    if src.name == "fp-lib-table":
        data = data[:data.index(' (lib (name "PocketMounts")')] + ")\n"
    (layout/src.name.replace(old,new).replace("PocketPack-r3","PocketPack-r4")).write_text(data)

b = pcb.LoadBoard(str(parent/"layout"/(old+".kicad_pcb")))
keep = []
for fp in list(b.GetFootprints()):
    fp.SetSheetfile(fp.GetSheetfile().replace(old,new))
for ref in refs:
    original = b.FindFootprintByReference(ref)
    post = pcb.FootprintLoad(str(lib), foot)
    post.SetFPID(pcb.LIB_ID("Mounting_Wuerth", foot))
    b.Add(post)
    if original.IsFlipped():
        post.Flip(post.GetPosition(), pcb.FLIP_DIRECTION_LEFT_RIGHT)
    post.SetOrientation(original.GetOrientation())
    post.SetPosition(original.GetPosition())
    post.SetPath(original.GetPath())
    post.SetSheetfile(original.GetSheetfile())
    post.SetSheetname(original.GetSheetname())
    post.SetReference(ref)
    post.SetValue(mpn)
    post.Reference().SetVisible(False)
    post.Value().SetVisible(False)
    for field, value in {"MPN":mpn,"LCSC":"C20598615","Datasheet":drawing}.items():
        post.SetField(field,value)
        post.GetField(field).SetVisible(False)
    srcpad = original.FindPadByNumber("1")
    pad = post.FindPadByNumber("1")
    pad.SetNet(srcpad.GetNet())
    pad.SetPinFunction(srcpad.GetPinFunction())
    pad.SetPinType(srcpad.GetPinType())
    b.Remove(original)
    post.SetUuid(original.m_Uuid)
    keep.append(original)
b.GetTitleBlock().SetTitle("4-inch Pocket / closed-bottom M1.6 mounts")
if b.GetTitleBlock().GetRevision():
    b.GetTitleBlock().SetRevision("Main 4-inch R4")
pcb.SaveBoard(str(layout/(new+".kicad_pcb")), b)
