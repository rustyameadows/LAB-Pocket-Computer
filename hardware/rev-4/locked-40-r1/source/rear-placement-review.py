"""Plot the before/after rear placement from the two native KiCad boards, in mm."""
from pathlib import Path
import re
import pcbnew as k
from PIL import Image, ImageDraw, ImageFont

k.SwigPyIterator.next = k.SwigPyIterator.__next__
root = Path(__file__).resolve().parents[1]
before = next((root.parent / "battery-shell-r1/electrical/40").glob("*.kicad_pcb"))
after = next((root / "40").glob("*.kicad_pcb"))
out = root / "review/LAB-40-rear-placement-r1.png"
im = Image.new("RGB", (1080, 1090), "#f5f4ee")
d = ImageDraw.Draw(im)
fonts = Path("/usr/share/fonts/truetype/dejavu")
def face(size, bold=False):
    return ImageFont.truetype(str(fonts / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)
d.text((62,34), "LAB Pocket  /  Rear placement", font=face(36,True),fill="#202729")
d.text((64,94), "Twenty keypad diodes move from the side rails to four banks between the speakers.",font=face(19),fill="#384446")
def panel(src, x0, title):
    b=k.LoadBoard(str(src))
    scale=5.0
    def pt(x,y):
        return (x0+round((141-x)*scale),193+round((y-28.235)*scale))
    def box(x0,y0,x1,y1):
        a,h=pt(x1,y0);c,j=pt(x0,y1)
        return [a,h,c,j]
    d.text((x0,143),title,font=face(24,True),fill="#263637")
    d.rounded_rectangle(box(61,28.235,141,192),radius=10,fill="#e0e4df",outline="#495959",width=3)
    for f in b.GetFootprints():
        if f.GetLayer()!=k.B_Cu:continue
        ref=f.GetReference(); bdy=f.GetBoundingBox(False,False)
        left,top,right,bottom=[k.ToMM(i) for i in [bdy.GetLeft(),bdy.GetTop(),bdy.GetRight(),bdy.GetBottom()]]
        body=box(left,top,right,bottom)
        diode=re.fullmatch(r"D(?:[1-9]|1[0-9]|20)",ref) is not None
        if diode:fill,stroke="#159283","#006153"
        elif ref.startswith(('LS','J','U','LED','MK')):fill,stroke="#b9c3bc","#586660"
        else:fill,stroke="#ced5ce","#839087"
        d.rectangle(body,fill=fill,outline=stroke,width=1)
        for p in f.Pads():
            if p.GetAttribute()==k.PAD_ATTRIB_NPTH:continue
            pb=p.GetBoundingBox()
            pr=box(*[k.ToMM(i) for i in [pb.GetLeft(),pb.GetTop(),pb.GetRight(),pb.GetBottom()]])
            d.rectangle(pr,fill=("#087465" if diode else "#9caaa0"))
        label={"LS1":"SPK 1","LS2":"SPK 2","U701":"GNSS","J4":"SD EXT","J3":"SD INT","J1":"USB-C"}.get(ref)
        if label:
            mid=((body[0]+body[2])/2,(body[1]+body[3])/2)
            d.text(mid,label,font=face(11,True),fill="#25312c",anchor="mm")
    d.rounded_rectangle(box(130,61.235,134,75.235),radius=10,fill="#f5f4ee",outline="#56645e")
    d.ellipse(box(64.65,38.35,66.95,40.65),fill="#f5f4ee",outline="#56645e")
panel(before,75,"Battery-shell layout")
panel(after,600,"Routed layout")
d.rectangle((75,1041,96,1054),fill="#159283")
d.text((108,1036),"D1–D20",font=face(16,True),fill="#273a37")
d.text((600,1036),"Rear view  ·  component envelopes and lands",font=face(15),fill="#43504b")
im.save(out)
