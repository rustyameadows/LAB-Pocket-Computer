"""Check PCB/schematic parity, drill output and R3 placements and net assignments."""
from pathlib import Path
from collections import defaultdict
import csv, json, re, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
import pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
repo,out=map(lambda v:Path(v).resolve(),sys.argv[1:3])
parent=repo/"hardware/rev-4/main-40-m2-r3"
old="LAB-40-M2-r3"
new="LAB-40-solid-posts-r4"
valid=out/"validation"
refs={"H41","H42","H43","H901","H902"}
def layout(path,stem):return path/"layout"/(stem+".kicad_pcb")
prev,current=[k.LoadBoard(str(p)) for p in (layout(parent,old),layout(out,new))]
def byref(board):return {f.GetReference():f for f in board.GetFootprints()}
before,after=byref(prev),byref(current)
assert before.keys()==after.keys()
def loc(f):return (tuple(f.GetPosition()),f.GetOrientationDegrees(),f.IsFlipped())
def nets(f):return sorted((p.GetNumber(),p.GetNetname()) for p in f.Pads() if p.GetNumber())
def pshape(f):return sorted((p.GetNumber(),tuple(p.GetPosition()),tuple(p.GetSize()),tuple(p.GetDrillSize()),p.GetLayerSet().FmtHex()) for p in f.Pads())
post_data={}
for ref,fp in after.items():
    orig=before[ref]
    assert loc(fp)==loc(orig) and nets(fp)==nets(orig),ref
    if ref not in refs:
        assert fp.GetFPIDAsString()==orig.GetFPIDAsString() and pshape(fp)==pshape(orig),ref
        continue
    assert fp.m_Uuid.AsString()==orig.m_Uuid.AsString()
    assert fp.GetFieldText("MPN")=="97730256330R" and fp.GetFieldText("LCSC")=="C20598615"
    pads=list(fp.Pads())
    assert all(p.GetDrillSize()==k.VECTOR2I(0,0) and p.GetAttribute()==k.PAD_ATTRIB_SMD for p in pads)
    land=fp.FindPadByNumber("1")
    face=k.B_Cu if fp.IsFlipped() else k.F_Cu
    other=k.F_Cu if fp.IsFlipped() else k.B_Cu
    assert land.IsOnLayer(face) and not land.IsOnLayer(other) and tuple(land.GetSize())==(4000000,4000000)
    assert len([p for p in pads if p.IsOnLayer(k.B_Paste if fp.IsFlipped() else k.F_Paste)])==4
    post_data[ref]={"pcb_xy_mm":[v/1e6 for v in fp.GetPosition()],"side":"rear" if fp.IsFlipped() else "front","copper_land_diameter_mm":4,"paste_windows":4,"drills":0}
def drills(folder,pcb):
    folder.mkdir()
    subprocess.run(["kicad-cli","pcb","export","drill","-o",str(folder)+"/",str(pcb)],check=True,capture_output=True)
    result=set()
    for path in folder.glob("*.drl"):
        tool_sizes={};tool=None
        for line in path.read_text().splitlines():
            match=re.fullmatch(r"(T[0-9]+)C([0-9.]+)",line)
            if match:tool_sizes[match[1]]=float(match[2])
            elif line in tool_sizes:tool=tool_sizes[line]
            elif match:=re.fullmatch(r"X([-0-9.]+)Y([-0-9.]+)",line):
                result.add((float(match[1]),-float(match[2]),tool))
    return result
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    prevhits=drills(tmp/"old",layout(parent,old))
    hits=drills(tmp/"new",layout(out,new))
    removed=prevhits-hits
    assert hits-prevhits==set()
    assert removed=={(*row["pcb_xy_mm"],3.) for row in post_data.values()},removed
    doc=tmp/"sch.xml"
    subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o",str(doc),str(out/"layout"/(new+".kicad_sch"))],check=True,capture_output=True)
    schem=ET.parse(doc)
    for ref in refs:
        part=schem.find(f".//components/comp[@ref='{ref}']")
        assert part.findtext("value")=="97730256330R" and part.findtext("footprint")==after[ref].GetFPIDAsString()
        assert part.findtext("fields/field[@name='LCSC']")=="C20598615"
grouped=defaultdict(list);placed={}
for r,f in sorted(after.items()):
    box=f.GetBoundingBox(False,False)
    placed[r]=dict(xy=[i/1e6 for i in f.GetPosition()],rear=f.IsFlipped(),bounds=[i/1e6 for i in [box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom()]])
    grouped[(f.GetValue(),f.GetFieldText("MPN") if f.GetField("MPN") else "",f.GetFPIDAsString(),f.GetFieldText("LCSC") if f.GetField("LCSC") else "")].append(r)
(valid/"physical-placement-r4.json").write_text(json.dumps(placed,sort_keys=True)+"\n")
with (valid/"populated-footprints-r4.csv").open("w") as file:
    wr=csv.writer(file);wr.writerow(["Designators","Value","MPN","Footprint","LCSC in layout","Quantity"])
    for key,rs in grouped.items():wr.writerow([",".join(rs),*key,len(rs)])
drc=json.loads((valid/"drc-r4.json").read_text())
erc=json.loads((valid/"erc-r4.json").read_text())
assert drc["violations"]==[] and drc["schematic_parity"]==[] and all(not sh["violations"] for sh in erc["sheets"])
current.BuildConnectivity()
audit={"components":len(after),"position_changes_vs_r3":0,"changed_pad_nets":0,"posts":post_data,
       "excellon_removed_xy_dia_mm":sorted(removed),"old_drill_hits":len(prevhits),"new_drill_hits":len(hits),
       "geometric_DRC":0,"schematic_parity_errors":0,"ERC":0,"sheets":len(erc["sheets"]),
       "copper_layers":current.GetCopperLayerCount(),"tracks_and_vias":len(current.GetTracks()),
       "native_open_connections":current.GetConnectivity().GetUnconnectedCount(False)}
(valid/"mount-and-drill-check-r4.json").write_text(json.dumps(audit,indent=2)+"\n")
print(audit)
