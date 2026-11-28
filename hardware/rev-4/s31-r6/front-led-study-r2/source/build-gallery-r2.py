"""Bundle the four installed R6 CAD front views and placement maps into an offline gallery."""
import argparse
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
from PIL import Image

parser=argparse.ArgumentParser(description=__doc__)
for name in ('review_r6','positions','out'):
    parser.add_argument(name,type=Path)
args=parser.parse_args()
photos={}
for size in ('34','40'):
    for key,state in [('bare','carrier-only'),('trim','accessory-on')]:
        with Image.open(args.review_r6/f'LAB-S31-{size}-front-{state}-r6.jpg') as im:
            assert im.size==(960,1250)
            buffer=BytesIO()
            im.save(buffer, format='WEBP', quality=89, method=6)
            photos[size+key]='data:image/webp;base64,'+b64encode(buffer.getvalue()).decode()
data=json.dumps(dict(photos=photos,placements=json.loads(args.positions.read_text())),separators=(',',':'))
template=Path(__file__).with_name('gallery-template-r2.html').read_text()
args.out.write_text(template.replace('__PAYLOAD__',data))
