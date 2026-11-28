"""Compose fixed-pitch light paths around the S31 keys, checked on both panel sizes."""
import argparse
import json
import math
from pathlib import Path
import runpy

import numpy as np

TAU = 2*math.pi
DESIGNS = [
    ('original','Star field',60,'Individual points leave long stretches of bare board between the keys.'),
    ('orbit','Crescent',96,'Four arcs share a centre. Their staggered ends leave an opening at the upper right.'),
    ('halos','Key halos',120,'Six lights outline each switch, with open space between the twenty clusters.'),
    ('cloud','Milky Way',156,'A loose diagonal band crosses the original stars, thinning out toward its edges.'),
    ('woven','Basket weave',156,'Four winding strands meet five crossbars in the gaps between key rows.'),
    ('chevron','Herringbone',192,'Mirrored diagonal rows meet at the centre and turn upward at the sides.'),
    ('marquee','Marquee',240,'Nested rounded borders gather the light along the edges and leave the middle quiet.'),
    ('tides','Tidal lines',300,'Fine waves run along two banks, leaving an open channel across the keypad.')
]


def ellipse(cx,cy,rx,ry,start,end,n=1100):
    t=np.linspace(math.radians(start),math.radians(end),n)
    return np.column_stack((cx+rx*np.cos(t),cy+ry*np.sin(t)))


def rounded_border(left,top,right,bottom,r):
    corners=[(right-r,top+r,-90,0),(right-r,bottom-r,0,90),
             (left+r,bottom-r,90,180),(left+r,top+r,180,270)]
    arcs=[ellipse(x,y,r,r,a,b,70) for x,y,a,b in corners]
    parts=[]
    for i,arc in enumerate(arcs):
        parts.extend([arc,np.linspace(arc[-1],arcs[(i+1)%4][0],300)])
    return np.vstack(parts)


class Study:
    def __init__(self,rev):
        r1=rev/'s31-r6/front-led-study-r1'
        geometry=runpy.run_path(str(r1/'source/placements-r1.py'))
        self.hosts=[geometry['host'](rev,s) for s in ('34','40')]
        self.prior=json.loads((r1/'LAB-S31-front-led-placements-r1.json').read_text())
        self.dense=json.loads((rev/'s31-r6/front-led-study-r2/LAB-S31-front-led-placements-r2.json').read_text())
        self.fixed=np.array(self.hosts[0]['originals'])
        self.layout={}
        self.margins={}

    def project(self,points,h):
        pts=np.array(points, dtype=float, copy=True)
        pts[:,0]=(pts[:,0]-101)*h['pitch']/self.hosts[0]['pitch']+101
        return np.round(pts,3)

    def obstacle_gap(self,points,h):
        x,y=points.T
        l,_,r,b=h['edges']
        gap=np.minimum.reduce([x-l-1,r-x-1,b-y-1,y-h['visible']])-h['half']
        for _,(left,top,right,bottom) in h['hits']:
            if bottom<113: continue
            sep=np.maximum.reduce([left-x,x-right,top-y,y-bottom])-h['half']
            gap=np.minimum(gap,sep)
        return gap

    def eligible(self, pts):
        pts=np.unique(np.round(pts,3),axis=0)
        mask=(pts[:,1]>=115.9)&(pts[:,1]<=189.8)
        for h in self.hosts:
            mask &= self.obstacle_gap(self.project(pts,h),h)>=.355
        return pts[mask]

    def path(self,paths,count,earlier=()):
        # Equal physical spacing along exposed portions of the paths. Holes left by
        # switches remain empty. The clearance floor also applies where paths cross.
        pts=self.eligible(np.vstack(paths))
        prior=np.vstack([self.fixed,*([np.asarray(earlier)] if len(earlier) else [])])
        distance=np.full(len(pts),np.inf)
        axis=np.full(len(pts),np.inf)
        def account(p):
            delta=np.abs(pts-p)
            np.minimum(distance,(delta**2).sum(axis=1),out=distance)
            np.minimum(axis,delta.max(axis=1),out=axis)
        for p in prior:account(p)
        chosen=[]
        for _ in range(count):
            i=int(np.argmax(np.where(axis>=2.025,distance,-1)))
            if axis[i]<2.025:raise ValueError(f'Only {len(chosen)} of {count} sites fit the paths')
            chosen.append(pts[i])
            account(pts[i])
        return np.array(chosen)

    def mirror_pairs(self, candidates, count, earlier=()):
        # Reject an entire pair if either side encounters a keepout.
        half=self.eligible(candidates)
        half=half[half[:,0]<99.9]
        limit=set(map(tuple,self.eligible(np.column_stack((202-half[:,0],half[:,1])))))
        half=np.asarray([p for p in half if (round(202-p[0],3),p[1]) in limit])
        chosen=self.path([half],count,earlier)
        return np.vstack([chosen,np.column_stack((202-chosen[:,0],chosen[:,1]))])

    def make(self):
        original=np.asarray(self.prior['34']['layouts']['stars'])
        self.layout['original']=original
        self.layout['orbit']=self.path([
            ellipse(101,152,31.7,32.7,-45,269),
            ellipse(101,152,26.0,27.0,-28,264),
            ellipse(101,152,20.3,21.3,12,242),
            ellipse(101,152,14.7,15.7,21,247)],76)
        halos=[]
        for x,y in self.hosts[0]['keys']:
            halos.extend([(x-4.8,y-2.8),(x+4.8,y-2.8),(x-4.8,y+3.0),(x+4.8,y+3.0),(x,y+7.7)])
        self.layout['halos']=np.array(halos)
        # Keep the entire original constellation and pull a second layer into one band.
        pool=self.dense['34']['layouts']['stars2']
        existing=set(map(tuple,original))
        pool=np.array([p for p in pool if tuple(p) not in existing])
        y=pool[:,1]
        spine=101-.63*(y-152)+5.0*np.sin((y-118)/68*TAU-.4)
        width=6.3+2.4*np.cos((y-150)*.108)
        density=np.exp(-.5*((pool[:,0]-spine)/width)**2)
        rng=np.random.default_rng(5290)
        order=np.argsort(-np.log(rng.uniform(.001,1,len(pool)))/(density+.014))
        self.layout['cloud']=np.vstack([original,pool[order[:96]]])
        ys=np.linspace(117.6,187.8,21)
        lanes=[np.column_stack((83+12*i+1.07*np.sin((ys-125.4)/17*TAU+i*math.pi),ys)) for i in range(4)]
        warp=np.round(np.vstack(lanes),3)
        assert len(self.eligible(warp))==len(warp)
        xs=np.linspace(67.8,100,840)
        threads=[]
        for i,(y,pairs) in enumerate(zip([117.12,133.96,150.96,167.96,185.05],[6,5,4,5,6])):
            seam=np.column_stack((xs,y+.66*np.cos((xs-101)/12*TAU+i*math.pi)))
            threads.extend(self.mirror_pairs(seam,pairs,warp))
        self.layout['woven']=np.vstack([warp,threads])
        # Start with an equally spaced diagonal lattice and select intact mirrored sites.
        xs=np.linspace(66.8,99.9,400)
        lines=[np.column_stack((xs,117+i*5.0-.60*(101-xs))) for i in range(22)]
        self.layout['chevron']=self.mirror_pairs(np.vstack(lines),86)
        self.layout['marquee']=self.path([
            rounded_border(67.0+d,116.65+d,135.0-d,189.4-d,max(2.5,7.6-d*.45))
            for d in (0,2.65,5.3,7.95,10.6,13.25,15.9)],220)
        xs=np.linspace(66.4,135.6,500)
        waves=[]
        for i in range(-17,18):
            if abs(i)<2:continue
            ys=152.5+3.25*i-.30*(xs-101)+6.2*np.sin((xs-100)*.091+i*.057)
            waves.append(np.column_stack((xs,ys)))
        self.layout['tides']=self.path(waves,280)

    def export(self):
        result={}
        for h in self.hosts:
            size=h['size']
            result[size]={k:self.prior[size][k] for k in ('existing','keys','edges')}
            layouts={}
            for tag,_,total,_ in DESIGNS:
                pts=self.project(self.layout[tag],h)
                if tag in ('original','cloud'):
                    # The archived constellation rounds each panel independently.
                    pts[:40]=self.prior[size]['layouts']['stars']
                if tag=='halos':
                    # Keep the same halo dimensions around each physical switch.
                    for i,(x,y) in enumerate(h['keys']):
                        pts[i*5:i*5+5]=np.asarray(self.layout[tag][i*5:i*5+5]) + [x-self.hosts[0]['keys'][i][0],0]
                    pts=np.round(pts,3)
                fixed=np.asarray(h['originals'])
                delta=np.abs(pts[:,None,:]-np.vstack([pts,fixed])[None,:,:]).max(axis=2)
                np.fill_diagonal(delta,np.inf)
                gap=min(float(delta.min()-2*h['half']),float(self.obstacle_gap(pts,h).min()))
                assert gap>=.35,(size,tag,gap)
                assert len(pts)+len(fixed)==total
                layouts[tag]=pts.tolist()
                self.margins[f'{size}/{tag}']=round(gap,3)
            result[size]['layouts']=layouts
        return {'designs':DESIGNS,'placements':result,'minimum_checked_gaps_mm':self.margins}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rev4',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    study=Study(args.rev4)
    study.make()
    data=study.export()
    args.out.write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(data['minimum_checked_gaps_mm'])
