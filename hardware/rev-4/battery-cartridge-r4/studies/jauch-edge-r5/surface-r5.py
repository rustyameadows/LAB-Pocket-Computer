"""Exterior only, in the drawing's pack-local coordinates (millimetres)."""
import numpy as np

def end_weight(x,y,ease):
    # Ease the whole end into a flat screw datum. This has no per-screw radial hollow.
    bend=np.minimum(7.5,.015*np.maximum(np.abs(x)-3.,0)**2)
    return 1-ease((np.abs(y)-30.-bend)/12.)

def low_hills(x,y,r2,r1):
    # A small Gaussian blur of the original hills preserves their positions.
    z=np.zeros_like(x,dtype=float)
    for dx,dy,w in ((0,0,.40),(-3,0,.15),(3,0,.15),(0,-3,.15),(0,3,.15)):
        ridge=4.95*r2['lobes'](x+dx,y+dy)
        z+=w*np.hypot(r1['hills'](x+dx,y+dy),ridge)
    return .46*z

def ridge(x,y):
    # Four broad crests across the length. They bend together and keep their pitch.
    across=y+.32*x+2.8*np.sin((x+4)/14.+y/57.)
    return .5+.5*np.cos(2*np.pi*across/25.8)

def crest(style,x,y,r2,r1):
    h=low_hills(x,y,r2,r1) if style=='hills' else .18+2.12*ridge(x,y)
    return h*end_weight(x,y,r2['ease'])

def deform(points,style,part,r2,r1):
    p=np.array(points,copy=True)
    x,y,z=points.T
    d,nx,ny=r2['boundary'](x,y)
    bx,by=x+d*nx,y+d*ny
    ease=r2['ease']
    top,seam=r2['TOP'],r2['SEAM']
    u,v=2.4-d,z-(top-2.4)
    depth=2.4-np.hypot(np.maximum(u,0),np.maximum(v,0))-np.minimum(np.maximum(u,v),0)
    outer=ease((1.14-depth)/.90)
    skin=ease((1.18-d)/.94)
    shoulder=outer*ease((7.-d)/4.35)
    if style=='hills':
        edge=r2['lobes'](bx,by)
        width=.42+2.08*edge
        drop=.20+1.75*edge
    else:
        edge=ridge(bx,by)
        width=.40+1.65*edge
        drop=.22+1.62*edge
    end=end_weight(bx,by,ease)
    width=width*shoulder*ease((z-1.35)/7)*end
    p[:,0]+=nx*width
    p[:,1]+=ny*width
    # Re-form the connector-end shoulder as one tangent arc. Its outer wall
    # stays on the tray wall and its flat top reaches past the flush screw.
    # The original V4 shoulder radius is 2.4 mm. Scale its two coordinates
    # together about the intersection of the top plane and outside wall.
    change=(2.4-1.68)/2.4
    end_arc=ease((-y-37.)/7.0)*ease((7.8-d)/4.)*outer*ease((z-seam)/.69)
    travel=change*end_arc*np.minimum(d,2.4)
    p[:,0]+=nx*travel
    p[:,1]+=ny*travel
    p[:,2]+=change*end_arc*(top-z)
    join=ease((z-1.35)/(seam-1.35))*(1-ease((z-seam)/(top-seam)))
    p[:,2]-=drop*skin*join*end
    if part=='tray':
        p[:,2]-=.33*ease((1.60-d)/.82)*ease((z-7.9)/(seam-7.9))*end
    else:
        p[:,2]+=crest(style,x,y,r2,r1)*outer*ease((z-seam)/(top-seam))
    return p
