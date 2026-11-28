"""Deterministic bit-fault tests and a synthetic low-contrast / blur comparison."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import numpy as np


def bits(indices):
    return sum(1<<i for i in indices)


def fault_test(font,n):
    names=list(font); masks=[bits(font[c]) for c in names]
    pairs=sorted((int((a^b).bit_count()),names[i]+names[j]) for i,a in enumerate(masks) for j,b in enumerate(masks) if i<j)
    results={}
    for flips in (1,2):
        good=tie=wrong=0
        for mi,base in enumerate(masks):
            # Count only competitors that could tie or beat the original after these faults.
            competitors=[other for other in masks if other!=base and (base^other).bit_count()<=flips*2]
            for changed in itertools.combinations(range(n),flips):
                observed=base^bits(changed)
                rival=min(((other^observed).bit_count() for other in competitors),default=n)
                if rival>flips:good+=1
                elif rival==flips:tie+=1
                else:wrong+=1
        results[str(flips)]={'unique_correct':good,'ambiguous':tie,'incorrect':wrong,'total':good+tie+wrong}
    return {'closest_pairs':[list(x) for x in pairs[:8]],'single_and_double_faults':results}


def optical(points,font,mode,pixels,sigma,noise,jitter,trials=96):
    # Both orientations use the same 82 mm field of view / pixel count, and a fixed seed.
    rng=np.random.default_rng(6103)
    coords=np.asarray(points)-np.mean([np.min(points,axis=0),np.max(points,axis=0)],axis=0)
    if mode=='docked':coords=np.column_stack([coords[:,1],-coords[:,0]])
    axis=(np.arange(pixels)+.5-pixels/2)*82/pixels
    yy,xx=np.meshgrid(axis,axis,indexing='ij')
    grid=np.column_stack([xx.ravel(),yy.ravel()])
    def stamps(shift):
        dif=grid[:,None,:]-coords[None,:,:]-shift
        return np.exp(-(dif*dif).sum(axis=2)/(2*sigma*sigma)).T
    names=list(font)
    masks=np.array([[float(i in font[c]) for i in range(68)] for c in names])
    templates=masks@stamps(np.zeros(2))
    templates-=templates.mean(axis=1,keepdims=True)
    templates/=np.linalg.norm(templates,axis=1,keepdims=True)
    correct=0;miss=Counter()
    for _ in range(trials):
        shift=rng.uniform(-jitter,jitter,size=2)
        signal=(masks*rng.uniform(.70,1.30,masks.shape))@stamps(shift)
        signal+=rng.normal(0,noise,signal.shape)
        signal-=signal.mean(axis=1,keepdims=True)
        scores=signal@templates.T
        for i,j in enumerate(scores.argmax(axis=1)):
            if i==j: correct+=1
            else:miss[names[i]+'→'+names[j]]+=1
    return {'unique_correct':correct,'total':trials*len(names),'frequent_errors':miss.most_common(5),
        'parameters':{'field_mm':82,'sensor_px':pixels,'spot_sigma_mm':sigma,'noise_sd_as_fraction_of_one_led_peak':noise,
            'random_offset_per_axis_mm':jitter,'led_gain_range':[.7,1.3],'trials_per_glyph':trials,'seed':6103}}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('maps',type=Path);ap.add_argument('out',type=Path)
    args=ap.parse_args();g=json.loads(args.maps.read_text());r={}
    for mode,font in g['glyphs'].items():
        r[mode]=fault_test(font,len(g['points']))
        for name,settings in [('dim',(20,2.5,.12,1.5)),('degraded',(12,4.3,.32,3.0))]:
            r[mode][name]=optical(g['points'],font,mode,*settings)
        print(mode,r[mode]['single_and_double_faults'],[(k,r[mode][k]['unique_correct'],r[mode][k]['frequent_errors']) for k in ('dim','degraded')])
    args.out.write_text(json.dumps(r,indent=2)+'\n')
