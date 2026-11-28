"""Place the simulated emitters on the R6 front render in native KiCad coordinates."""
import argparse
import base64
import io
import json
from pathlib import Path
from PIL import Image
import numpy as np
p=argparse.ArgumentParser(description=__doc__)
for name in ('maps','photo','out'):p.add_argument(name,type=Path)
a=p.parse_args();d=json.loads(a.maps.read_text())
pts=np.asarray(d['points']);d['cx'],d['cy']=((pts.min(0)+pts.max(0))/2).tolist()
s=1250/182;mid=(d['edges'][1]+d['edges'][3])/2
x=480+(d['cx']-101)*s;y=625+(d['cy']-mid)*s
photo=Image.open(a.photo).convert('RGB')
assert photo.size==(960,1250)
crop=photo.transform((760,760),Image.Transform.EXTENT,(x-41*s,y-41*s,x+41*s,y+41*s),Image.Resampling.BICUBIC)
rgb=np.asarray(crop,dtype=float)
rgb=rgb*.235+np.array([2.4,4.5,4.0])
buf=io.BytesIO();Image.fromarray(np.uint8(rgb)).save(buf,'WEBP',quality=94)
d['photo']='data:image/webp;base64,'+base64.b64encode(buf.getvalue()).decode()
template=Path(__file__).with_name('preview-r1.html').read_text()
a.out.write_text(template.replace('__DATA__',json.dumps(d,separators=(',',':'))))
