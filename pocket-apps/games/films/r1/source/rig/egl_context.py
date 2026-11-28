import ctypes as C
from ctypes import c_int as I,c_uint as U,c_float as F,c_void_p as P,c_char_p as S, POINTER
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2')
def libfn(lib,name,r,*a):
    f=getattr(lib,name);f.restype=r;f.argtypes=list(a);return f
def egl(n,r,*args):return libfn(E,'egl'+n,r,*args)
def gl(n,r,*args):return libfn(G,'gl'+n,r,*args)
def arr(*a):return (I*len(a))(*a)
def context(size):
    display=egl('GetPlatformDisplay',P,U,P,POINTER(I))(0x31DD,None,None)
    assert display and egl('Initialize',U,P,POINTER(I),POINTER(I))(display,None,None)
    cfg=P();n=I()
    assert egl('ChooseConfig',U,P,POINTER(I),POINTER(P),I,POINTER(I))(display,arr(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3038),C.byref(cfg),1,C.byref(n)) and n.value
    egl('BindAPI',U,U)(0x30A0)
    ctx=egl('CreateContext',P,P,P,P,POINTER(I))(display,cfg,None,arr(0x3098,3,0x3038))
    surf=egl('CreatePbufferSurface',P,P,P,POINTER(I))(display,cfg,arr(0x3057,size,0x3056,size,0x3038))
    assert ctx and surf and egl('MakeCurrent',U,P,P,P,P)(display,surf,surf,ctx)
    print(gl('GetString',S,U)(0x1F01),flush=True)
if __name__=='__main__':context(1536)
