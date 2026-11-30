"""Create the placement sheet from the three native Blender views."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

review = Path(sys.argv[1])
prefix = "LAB-40-KOTL-"
canvas = Image.new("RGB", (1590,1000), "#f7f7f3")
draw = ImageDraw.Draw(canvas)
def text(x, y, value, size, heavy=False):
    face = "Heavy" if heavy else "Regular"
    f = ImageFont.truetype(f"/usr/share/fonts/truetype/lato/Lato-{face}.ttf", size)
    draw.text((x,y), value, font=f, fill="#293431")

text(32, 16, "Pocket  /  Rear haptic motor", 42, True)
text(32, 72, "4-inch board   ·   KOTL C0820B006F   ·   Ø8 mm   ·   2.45 mm installed height", 24)
text(32, 129, "Rear view", 25, True)
text(643, 129, "Off the dock", 25, True)
text(643, 548, "Fully seated", 25, True)
whole = Image.open(review / (prefix+"docked-rear-r1.jpg"))
x, y = 32, 171
w, h = 582, 774
canvas.paste(whole.resize((w,h),Image.Resampling.LANCZOS), (x,y))
markers = json.loads((review/"motor-image-centers-r1.json").read_text())
mx, my = markers["overview"]
cx, cy = x+mx*w/whole.width, y+my*h/whole.height
r = 21
draw.ellipse((cx-r,cy-r,cx+r,cy+r),outline="#ffd77a",width=3)
for file, y in [("corner-free",171),("corner-seated",590)]:
    view = Image.open(review / (prefix+file+"-r1.jpg"))
    crop = ImageOps.fit(view,(916,355),method=Image.Resampling.LANCZOS,centering=(.5,.5))
    canvas.paste(crop,(643,y))
text(32, 956, "Modeled clearance from the motor and leads to the dock and to the battery pack is 2.05 mm each.", 21)
canvas.save(review / (prefix+"placement-review-r1.jpg"),quality=95,subsampling=0)
