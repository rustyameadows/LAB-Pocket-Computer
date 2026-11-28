"""Check carrier landings, cutout and retained display position against the native PCB."""
from pathlib import Path
import json,sys,math,pcbnew as k
k.SwigPyIterator.next=k.SwigPyIterator.__next__
root=Path(sys.argv[1])
def clearance(a,b):
    return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
for s,p in json.loads((root/'source/panel-envelopes-r5.json').read_text()).items():
    datum=json.loads((root/'source/mount-datums-r5.json').read_text())[s]
    board=k.LoadBoard(str(root/s/f'LAB-Pocket-S31-{s}-r5.kicad_pcb'));pads=list(board.GetPads())
    top=192-p['board_height'];W=p['board_width'];left=101-W/2
    coords=[]
    for item in board.GetDrawings():
        if item.GetLayer()==k.Dwgs_User and isinstance(item,k.PCB_SHAPE):
            coords.extend([(p.x/1e6,p.y/1e6) for p in (item.GetStart(),item.GetEnd())])
    xx,yy=zip(*coords)
    m=p['active_margin'];assert all(abs(v-m)<.001 for v in (min(xx)-left,left+W-max(xx),min(yy)-top,top+W-max(yy)))
    checks=[]
    for side in (-1,1):
        edge=101+side*W/2
        for y in datum['clip_board_y']:
            for layer,inward,halfwidth in [(k.F_Cu,.97,.49),(k.B_Cu,.55,1.725)]:
                xa,xb=sorted([edge,edge-side*inward]);yy=y+math.copysign(3.2,top+W/2-y) if layer==k.F_Cu else y
                checks.append((f'{edge},{yy} {k.LayerName(layer)}',(xa,yy-halfwidth,xb,yy+halfwidth),layer))
    hx,hy=datum['hole_board_xy']
    xmin=101-p['active']/2-p['active_left']-1.47
    checks.append(('key foot F.Cu',(xmin,hy-1.50,hx+1.70,hy+1.50),k.F_Cu))
    result={}
    for label,rect,layer in checks:
        values=[]
        for pad in pads:
            if not pad.IsOnLayer(layer):continue
            bb=pad.GetBoundingBox();bounds=tuple(v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()))
            values.append((clearance(rect,bounds),pad.GetParentFootprint().GetReference()))
        distance,ref=min(values);assert distance>=.18,(label,ref,distance);result[label]=(round(distance,3),ref)
    (root/'validation'/f'land-clearance-{s}-r5.json').write_text(json.dumps(result,indent=2)+'\n')
    print(s, 'min conservative contact-to-pad clearance', min(v[0] for v in result.values()))
