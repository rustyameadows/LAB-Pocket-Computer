"""Bundle the placement maps with the same embedded front renders used in R3."""
import argparse
import json
from pathlib import Path
import re
p=argparse.ArgumentParser(description=__doc__)
for name in ('maps','r3_gallery','out'):
    p.add_argument(name,type=Path)
a=p.parse_args()
maps=json.loads(a.maps.read_text())
payload=re.search(r'<script id="payload" type="application/json">(.*?)</script>',a.r3_gallery.read_text(),re.S)
maps['photos']=json.loads(payload.group(1))['photos']
template=Path(__file__).with_name('gallery-template-r4.html').read_text()
a.out.write_text(template.replace('__PAYLOAD__',json.dumps(maps,separators=(',',':'))))
