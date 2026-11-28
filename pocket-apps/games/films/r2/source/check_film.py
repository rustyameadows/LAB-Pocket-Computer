"""Decode the deliverable, match projected LCD samples and measure the key-light wave."""
import hashlib,json,sys,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import gi
gi.require_version('Gst','1.0')
from gi.repository import Gst
from render import capture,settings,SHOTS
from cameras import pose
Gst.init(None)
kind,take,cache,movie,out=sys.argv[1:6]
folder=Path(take);frames,panel=capture(folder);n=len(frames)
events=json.loads((folder/'events.json').read_text())
metadata=subprocess.check_output(['gst-discoverer-1.0',movie],text=True)
for entry in ['Width: 1080','Height: 1350','Frame rate: 30/1','H.264']:assert entry in metadata,metadata
assert 'audio #' not in metadata
g=Gst.parse_launch('filesrc name=f ! qtdemux ! h264parse ! avdec_h264 max-threads=3 ! videoconvert ! videoscale ! video/x-raw,format=RGB,width=540,height=675 ! appsink name=s sync=false max-buffers=2')
g.get_by_name('f').set_property('location',movie)
sink=g.get_by_name('s')
u,v=np.meshgrid(np.linspace(.035,.965,33),np.linspace(.035,.965,33));u=u.ravel();v=v.ravel()
lcd=np.c_[u*71.93-35.965,77.8475-v*71.93,np.full(len(u),6.222),np.ones(len(u))]
centers=np.c_[np.fromfile(Path(cache)/'front-centers.f32','<f4').reshape(20,3),np.ones(20)]
def project(points,projection):
    projected=points@projection.T
    return (projected[:,:2]/projected[:,3:]*[.5,-.5]+.5)*[540,675]
def matrix(i):
    j,t,(z,aim)=settings(kind,i,n)
    _,_,pv=pose(j,t);target=pv@np.array([0.,aim,4.,1.])
    for a in (0,1):pv[a]=z*(pv[a]-target[a]/target[3]*pv[3])
    return pv
shots=[x[0] for x in SHOTS[kind]]+[n]
chosen=[(a+b)//2 for a,b in zip(shots,shots[1:])]
sheet=Image.new('RGB',(4*216,270*((len(chosen)+3)//4)),'#222')
red=[];idle=[];white=[];lcd_errors=[]
i=0;previous=None
# Isolate the rear contribution by re-rendering the same sample with rear
# drives at idle, leaving the front lights, LCD, camera and exposure identical.
from game_film import Renderer
rig=Renderer(cache)
rear_idle=frames[0][1][:12]
rear_checks=[]
probes=set()
for event,kind_of_event,source in events:
    if kind_of_event in ('pickup','finish'):
        for offset in ([10,21] if kind_of_event=='finish' else [10]):
            if event+offset<n:probes.add(event+offset)
g.set_state(Gst.State.PLAYING)
while sample:=sink.emit('pull-sample'):
    b=sample.get_buffer();ok,m=b.map(Gst.MapFlags.READ);assert ok
    data=bytes(m.data);b.unmap(m)
    if i==0:first_pts=b.pts
    assert abs((b.pts-first_pts)/Gst.SECOND-i/30)<.001
    digest=hashlib.blake2b(data,digest_size=8).digest()
    assert digest!=previous,(kind,i,'frozen video frame');previous=digest
    photo=np.frombuffer(data,np.uint8).reshape(675,540,3).astype(float)
    mat=matrix(i)
    if i in probes:
        j,t,framing=settings(kind,i,n)
        screen=panel(frames[i][0]);lights=frames[i][1]
        settle=min(1.,i/74.);ambient=.81-.14*settle*settle*(3-2*settle)
        def reference(levels):
            pic=rig.frame(j,t,screen,levels,ambient,framing)
            return np.asarray(pic.resize((540,675),Image.Resampling.LANCZOS),dtype=float)
        active=reference(lights);idle_rear=reference(rear_idle+lights[12:])
        # The comparison changes only the rear LEDs. Keep pixels with clearly
        # measurable light, so the H.264 encoding noise cannot decide the result.
        mask=np.max(np.abs(active-idle_rear),axis=2)>24
        if mask.sum()>=250:
            # Use the channel selected by the signal threshold. Averaging over
            # all three dilutes the red-only reward with two unchanged channels.
            channel=np.argmax(np.abs(active[mask]-idle_rear[mask]),axis=1)
            index=np.arange(len(channel))
            observed=photo[mask][index,channel]
            err=float(np.mean(np.abs(observed-active[mask][index,channel])))
            other=float(np.mean(np.abs(observed-idle_rear[mask][index,channel])))
            assert err+9<other,(i,err,other)
            rear_checks.append([i,int(mask.sum()),round(err,1),round(other,1)])
    if i in chosen:
        pix=panel(frames[i][0]);arr=np.array(pix,dtype=float)
        samples=[]
        for k,(x,y) in enumerate(project(lcd,mat)):
            px,py=round(x),round(y)
            if px<2 or py<2 or px>537 or py>672:continue
            sx,sy=round(u[k]*719),round(v[k]*719)
            roi=arr[sy-4:sy+5,sx-4:sx+5]
            if np.max(np.ptp(roi,axis=(0,1)))<10:
                samples.append(np.mean(np.abs(arr[sy,sx]-photo[py,px])))
        assert len(samples)>38
        lcd_errors.append(round(float(np.mean(samples)),1))
        k=chosen.index(i);sheet.paste(Image.frombytes('RGB',(540,675),data).resize((216,270),Image.Resampling.LANCZOS),(k%4*216,k//4*270))
    for (x,y),rgb in zip(project(centers,mat),frames[i][1][12:]):
        px,py=round(x),round(y)
        if not (3<=px<537 and 3<=py<672):continue
        core=photo[py-2:py+3,px-2:px+3]
        delta=float(np.percentile(core[:,:,0]-core[:,:,1],75))
        if rgb[0]>=180 and rgb[1]<20:red.append(delta)
        elif rgb[0]<90 and rgb[1]<20:idle.append(delta)
        if rgb[0]==rgb[1] and rgb[0]>=140:white.append(float(np.mean(core)))
    i+=1
g.set_state(Gst.State.NULL)
assert i==n and max(lcd_errors)<22,(i,n,lcd_errors)
assert len(red)>50 and len(white)>10
assert len(rear_checks)>=5, rear_checks
assert np.median(red)>np.median(idle)+25,(np.median(red),np.median(idle))
result={'frames':n,'seconds':round(n/30,2),'shots':len(chosen),'audio_tracks':0,
        'rear_only_comparisons_frame_pixels_active_error_idle_error':rear_checks,'captures':events,'lcd_sample_error_by_shot':lcd_errors,'red_minus_green_at_ripple':round(float(np.median(red)),1),'red_minus_green_at_idle_red':round(float(np.median(idle)),1),'white_wave_core_level':round(float(np.median(white)),1)}
dest=Path(out)
sheet.save(dest/(kind+'-decoded.jpg'),quality=92)
(dest/(kind+'-proof.json')).write_text(json.dumps(result,indent=2))
print(kind,result)
