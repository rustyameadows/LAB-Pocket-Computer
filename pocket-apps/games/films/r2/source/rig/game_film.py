"""Render native game frames on the released four-inch R4 assembly.

The illumination and the display are sampled at the same instant from the running UI.
The die pass shares the depth buffer with the assembly: button metal and the display
bezel can occlude individual lamps as the camera moves.
"""
from pathlib import Path
import subprocess
import ctypes as C
import numpy as np
from PIL import Image, ImageChops, ImageFilter
from egl_context import gl, context, I, U, S, P, F
from cameras import WIDTH, HEIGHT, pose, cut

ROOT = Path(__file__).resolve().parent
VERTEX = """#version 300 es
layout(location=0) in vec3 pos;
layout(location=1) in float lampIndex;
uniform mat4 dest, proj0, proj1;
out highp vec4 ref0, ref1;
out highp vec3 world;
flat out highp int lamp;
void main(){
    vec4 point = vec4(pos,1.);
    gl_Position=dest*point;
    ref0=proj0*point; ref1=proj1*point;
    world=pos; lamp=int(lampIndex+.5);
}"""
FRAGMENT = """#version 300 es
precision highp float;
precision highp sampler2D;
in highp vec4 ref0,ref1; in highp vec3 world; flat in highp int lamp;
out vec4 result;
uniform sampler2D plate0,plate1,depth0,depth1,lcd,transport;
uniform float mixTime,studio;
uniform int mode;
uniform vec3 centers[32],leds[32];
vec2 projectUV(vec4 p){return p.xy / p.w * vec2(.5,-.5) + .5;}
float visible(sampler2D depth, vec4 p, vec2 uv){
    if(any(lessThan(uv,vec2(0)))||any(greaterThan(uv,vec2(1))))return 0.;
    vec2 encoded = floor(texture(depth,uv).rg*255.+.5);
    float z = dot(encoded,vec2(256,1))/64.;
    return 1.-smoothstep(.28,1.55,p.w-z);
}
void main(){
    if(mode>=4){
        float z=floor(ref0.w*64.+.5);
        result=vec4(floor(z/256.)/255.,mod(z,256.)/255.,mode==4?0.:1.,1.);
        return;
    }
    if(mode==2){
        vec2 uv=vec2((world.x+35.965)/71.93,(77.8475-world.y)/71.93);
        float reflection=mix(.019,.046,1.-uv.y)*studio;
        result=vec4(texture(lcd,uv).rgb*.932+reflection,1.); return;
    }
    if(mode==-1 || mode==-2){
        vec3 c=leds[lamp];
        float level=max(c.r,max(c.g,c.b));
        vec3 hue=c/max(.001,level);
        // Saturated diffusion through the optical package; the middle goes toward white
        // only at peak drive. The separate glare pass uses just visible emitting silicon.
        vec2 local=(world.xy-centers[lamp].xy)/(lamp<12?1.67:.54);
        float center=1.-smoothstep(.2,1.30,length(local));
        vec3 core=mix(hue,vec3(1),.08+.19*center);
        float gain=pow(level,.53);
        if(mode==-2){result=vec4(hue*gain,1.);return;}
        float surface=.22*studio+center*.065*studio;
        result=vec4(clamp(vec3(surface)*(1.-gain)+core*min(1.,gain*1.12),0.,1.),1.);
        return;
    }
    vec2 uv0=projectUV(ref0), uv1=projectUV(ref1);
    float w0=(1.-mixTime)*(.001+visible(depth0,ref0,uv0));
    float w1=mixTime*(.001+visible(depth1,ref1,uv1));
    vec3 base=(texture(plate0,uv0).rgb*w0+texture(plate1,uv1).rgb*w1)/(w0+w1);
    base*=studio;
    if(mode==1 && world.y<0. && world.z>-.18){
        int cx=clamp(int(floor((world.x+27.)/13.5+.5)),0,4);
        int cy=clamp(int(floor((-11.112-world.y)/17.+.5)),0,3);
        vec3 normal=normalize(cross(dFdx(world),dFdy(world)));
        vec3 irradiance=vec3(0);
        for(int row=max(cy-1,0);row<=min(cy+1,3);++row){
            for(int col=max(cx-1,0);col<=min(cx+1,4);++col){
                int id=12+row*5+col;
                vec3 delta=world-centers[id]; float r2=dot(delta,delta);
                if(r2<110.){
                    vec3 c=leds[id]; float level=max(c.r,max(c.g,c.b));
                    float incidence=abs(dot(normal,normalize(-delta+vec3(0,0,.18))));
                    float gain=pow(level,1.6)*(3.7+2.2*smoothstep(.55,.95,level));
                    float diffuse=gain*(.35+.65*incidence)/(.93+.24*r2);
                    irradiance+=(c/max(.001,level))*diffuse*(1.-smoothstep(63.,110.,r2));
                }
            }
        }
        base=1.-(1.-base)*exp(-irradiance);
    }
    // Every rear diffuser faces the table. The source mask follows the actual
    // circular package material. The floor response includes board and battery
    // shadows pre-traced from five points over each aperture.
    if(abs(world.x)<80. && abs(world.y)<109. && (mode==0 || world.z<2.2)){
        vec3 energy=vec3(0.);
        vec3 normal=normalize(cross(dFdx(world),dFdy(world)));
        for(int id=0; id<12; id++){
            vec3 c=leds[id];
            float drive=max(c.r,max(c.g,c.b));
            if(drive<.0001)continue;
            vec2 delta=world.xy-centers[id].xy;
            if(max(abs(delta.x),abs(delta.y))>=41.8)continue;
            vec3 hue=c/drive;
            vec3 linearRadiance=pow(hue,vec3(2.15))*drive;
            if(mode==0){
                vec2 tile=vec2(float(id%3),float(id/3));
                vec2 lut=(tile+.5+delta/84.)/vec2(3.,4.);
                float rootFlux=textureLod(transport,lut,0.).r;
                energy+=linearRadiance*rootFlux*rootFlux*13.;
            }else{
                float r2=dot(delta,delta);
                float h=centers[id].z-world.z;
                // Downward direct emission covers the rear hardware. Positive-z
                // surfaces receive at most a little reflected light from the table.
                float direct=h>.08?max(0.,h)/sqrt(r2+h*h+.2):0.;
                float surfaceFacing=max(0.,dot(normal,normalize(centers[id]-world+vec3(0,0,.0001))));
                float under=6.*direct*surfaceFacing/(1.+.060*(r2+h*h));
                float rebound=.49*exp(-r2/115.)*exp(-max(0.,world.z+2.)*.11);
                rebound*=smoothstep(28.,41.,abs(world.x))*(1.-.85*max(0.,normal.z));
                energy+=linearRadiance*(under+rebound);
            }
        }
        if(max(energy.r,max(energy.g,energy.b))>.0001){
            vec3 scene=pow(clamp(base,0.,1.),vec3(2.2));
            vec3 illuminated=scene+(1.-scene)*(1.-exp(-energy));
            base=pow(illuminated,vec3(1./2.2));
        }
    }
    result=vec4(base,1.);
}"""
def address(array):
    return P(array.ctypes.data)

def program():
    p=gl('CreateProgram',U)()
    for kind,source in ((0x8b31,VERTEX),(0x8b30,FRAGMENT)):
        obj=gl('CreateShader',U,U)(kind)
        data=S(source.encode())
        gl('ShaderSource',None,U,I,C.POINTER(S),C.POINTER(I))(obj,1,C.byref(data),None)
        gl('CompileShader',None,U)(obj)
        success=I()
        gl('GetShaderiv',None,U,U,C.POINTER(I))(obj,0x8b81,C.byref(success))
        if not success.value:
            buf=C.create_string_buffer(6000)
            gl('GetShaderInfoLog',None,U,I,C.POINTER(I),P)(obj,6000,None,buf)
            raise RuntimeError(buf.value)
        gl('AttachShader',None,U,U)(p,obj)
    gl('LinkProgram',None,U)(p)
    ok=I()
    gl('GetProgramiv',None,U,U,C.POINTER(I))(p,0x8b82,C.byref(ok))
    if not ok.value:
        raise RuntimeError('Unable to link welcome light material')
    gl('UseProgram',None,U)(p)
    return {name:gl('GetUniformLocation',I,U,S)(p,name.encode()) for name in
            ('dest','proj0','proj1','mixTime','studio','mode','plate0','plate1','depth0','depth1','lcd','transport','leds[0]','centers[0]')}

active=gl('ActiveTexture',None,U)
texture=gl('BindTexture',None,U,U)
bind=gl('BindBuffer',None,U,U)
attr=gl('VertexAttribPointer',None,U,I,U,U,I,P)
enable_attr=gl('EnableVertexAttribArray',None,U)
disable_attr=gl('DisableVertexAttribArray',None,U)
draw=gl('DrawArrays',None,U,I,I)
clear=gl('Clear',None,U)
clear_color=gl('ClearColor',None,F,F,F,F)
viewport=gl('Viewport',None,I,I,I,I)
integer=gl('Uniform1i',None,I,I)
scalar=gl('Uniform1f',None,I,F)
vec3=gl('Uniform3fv',None,I,I,P)
matrix=gl('UniformMatrix4fv',None,I,I,U,P)
enable=gl('Enable',None,U)
disable=gl('Disable',None,U)
depth_func=gl('DepthFunc',None,U)
read=gl('ReadPixels',None,I,I,I,I,U,U,P)
refresh_mips=gl('GenerateMipmap',None,U)
def new_texture(unit,img,depth=False):
    active(0x84c0+unit); handle=U()
    gl('GenTextures',None,I,C.POINTER(U))(1,C.byref(handle))
    texture(0xde1,handle.value)
    arr=np.ascontiguousarray(img.convert('RGB'))
    gl('PixelStorei',None,U,I)(0x0cf5,1)
    gl('TexImage2D',None,U,I,I,I,I,I,U,U,P)(0xde1,0,0x1907,img.width,img.height,0,0x1907,0x1401,address(arr))
    params=gl('TexParameteri',None,U,U,I)
    params(0xde1,0x2800,0x2600 if depth else 0x2601)
    params(0xde1,0x2801,0x2600 if depth else 0x2703)
    params(0xde1,0x2802,0x812f); params(0xde1,0x2803,0x812f)
    if not depth:refresh_mips(0xde1)
    return handle.value

def read_image(w,h):
    rgba=np.empty((h,w,4),np.uint8)
    read(0,0,w,h,0x1908,0x1401,address(rgba))
    return Image.fromarray(rgba[::-1].copy()).convert('RGB')

def buffer(array):
    array=np.ascontiguousarray(array,dtype=np.float32)
    handle=U()
    gl('GenBuffers',None,I,C.POINTER(U))(1,C.byref(handle)); bind(0x8892,handle.value)
    gl('BufferData',None,U,C.c_ssize_t,P,U)(0x8892,array.nbytes,address(array),0x88e4)
    return handle.value,len(array),array.shape[1]

def quad(x0,y0,x1,y1,z):
    return ((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y0,z),(x1,y1,z),(x0,y1,z))

def floor_extension(plate,depth):
    size=(280,350)
    mask=depth.getchannel('B').filter(ImageFilter.MaxFilter(3))
    keep=Image.eval(mask,lambda x:255-x)
    weight=keep.resize(size,Image.Resampling.BOX)
    colors=np.asarray(plate)
    premul=Image.fromarray(np.uint8(colors*(np.asarray(keep,np.float32)[:,:,None]/255))).resize(size,Image.Resampling.BOX)
    estimate=np.empty((size[1],size[0],3),np.float32); estimate[:]=[151,152,148]
    for radius in (100,45,20,9,4):
        w=np.asarray(weight.filter(ImageFilter.BoxBlur(radius)),np.float32)
        p=np.asarray(premul.filter(ImageFilter.BoxBlur(radius)),np.float32)
        valid=w>6
        estimate[valid]=p[valid]*255/w[valid,None]
    extension=Image.fromarray(np.uint8(np.clip(estimate,0,255))).resize(plate.size,Image.Resampling.BILINEAR)
    return Image.composite(extension,plate,mask)

class Renderer:
    def __init__(self,cache):
        self.cache=Path(cache)
        context(1536)
        self.u=program(); enable(0x0b71); disable(0x0bd0)
        self.body=buffer(np.fromfile(self.cache/'board.f32','<f4').reshape(-1,3))
        # Geometry and signals use one PCB order: rear 1..12, then front 13..32.
        dies=[];centers=[]
        for bank,offset in [('rear',0),('front',12)]:
            mesh=np.fromfile(self.cache/(bank+'-dies.f32'),'<f4').reshape(-1,4)
            mesh[:,3]+=offset
            dies.append(mesh)
            centers.append(np.fromfile(self.cache/(bank+'-centers.f32'),'<f4').reshape(-1,3))
        self.dies=buffer(np.concatenate(dies))
        self.centers=np.concatenate(centers)
        vec3(self.u['centers[0]'],32,address(self.centers))
        self.floor=buffer(quad(-1200,-1200,1200,1200,-8.095))
        self.lcd=buffer(quad(-35.965,5.9175,35.965,77.8475,6.222))
        self.samples={}
        self.screen=None
        for i,n in enumerate(('plate0','plate1','depth0','depth1','lcd','transport')):integer(self.u[n],i)
        self.screen_tex=new_texture(4,Image.new('RGB',(720,720)))
        self.transfer_tex=new_texture(5,Image.open(self.cache/'floor-transfer.png'))
    def matrix(self,name,m):
        matrix(self.u[name],1,0,address(np.ascontiguousarray(m.T,dtype=np.float32)))
    def draw(self,geometry,mode):
        handle,count,stride=geometry
        bind(0x8892,handle); attr(0,3,0x1406,0,stride*4,None); enable_attr(0)
        if stride==4:
            attr(1,1,0x1406,0,16,P(12)); enable_attr(1)
        else: disable_attr(1)
        integer(self.u['mode'],mode); draw(4,0,count)
    def anchor(self,j,k):
        if (j,k) in self.samples:return self.samples[j,k]
        plate=Image.open(self.cache/('%02d-%d.jpg'%(j,k))).convert('RGB')
        _,_,pv=pose(j,k*.5,1.17)
        viewport(0,0,*plate.size); clear_color(0,0,0,0); clear(0x4100)
        for n in ('dest','proj0','proj1'):self.matrix(n,pv)
        self.draw(self.floor,4); self.draw(self.body,5); self.draw(self.lcd,5)
        depth=read_image(*plate.size)
        ids=(new_texture(0,plate),new_texture(1,floor_extension(plate,depth)),new_texture(2,depth,True))
        self.samples[j,k]=(pv,ids)
        return pv,ids
    def frame(self,j,t,screen,leds,scene_level,framing=None):
        led=np.asarray(leds,np.float32)
        if led.shape!=(32,3) or not np.isfinite(led).all() or led.min()<0 or led.max()>255:
            raise ValueError('Expected twelve rear and twenty front RGB888 lamps in wire order')
        if not 0<=scene_level<=1:raise ValueError('Scene light must be between 0 and 1')
        if screen.size!=(720,720):raise ValueError('Film needs a native 720 x 720 screen')
        signal=np.ascontiguousarray(led/255.)
        vec3(self.u['leds[0]'],32,address(signal)); scalar(self.u['studio'],scene_level)
        k=int(t>.5)
        for key in list(self.samples):
            if key not in ((j,k),(j,k+1)):
                _,ids=self.samples.pop(key)
                gl('DeleteTextures',None,I,C.POINTER(U))(3,(U*3)(*ids))
        p0,a=self.anchor(j,k); p1,b=self.anchor(j,k+1)
        _,_,pv=pose(j,t)
        if framing is not None:
            zoom, y = framing
            target = pv @ np.array([0.,y,4.,1.])
            pv = pv.copy()
            for axis in (0,1):
                pv[axis] = zoom*(pv[axis]-target[axis]/target[3]*pv[3])
        u=lambda x:.23*x+.77*x*x*(3.-2*x)
        scalar(self.u['mixTime'],(u(t)-u(k*.5))/(u((k+1)*.5)-u(k*.5)))
        clear_color(.253*scene_level,.259*scene_level,.259*scene_level,1)
        viewport(0,0,WIDTH,HEIGHT); clear(0x4100)
        for n,m in (('dest',pv),('proj0',p0),('proj1',p1)):self.matrix(n,m)
        for unit,tx in enumerate((a[1],b[1],a[2],b[2],self.screen_tex,self.transfer_tex)):
            active(0x84c0+unit); texture(0xde1,tx)
        self.draw(self.floor,0)
        for unit,tx in enumerate((a[0],b[0])):
            active(0x84c0+unit); texture(0xde1,tx)
        self.draw(self.body,1)
        # These are original submeshes of the board, so equality is the correct depth test.
        depth_func(0x0203); self.draw(self.dies,-1)
        if self.screen is not screen:
            active(0x84c4); texture(0xde1,self.screen_tex)
            pixels=np.ascontiguousarray(screen.convert('RGB'))
            gl('TexSubImage2D',None,U,I,I,I,I,I,U,U,P)(0xde1,0,0,0,720,720,0x1907,0x1401,address(pixels))
            refresh_mips(0xde1); self.screen=screen
        disable(0x0b71); self.draw(self.lcd,2); enable(0x0b71)
        photo=read_image(WIDTH,HEIGHT)
        if signal.max()>0:
            clear_color(0,0,0,0); clear(0x4000)
            self.draw(self.dies,-2)
            emit=read_image(WIDTH,HEIGHT)
            small=emit.reduce(3)
            close=small.filter(ImageFilter.GaussianBlur(1.75))
            far=small.filter(ImageFilter.GaussianBlur(4.8))
            glow=ImageChops.add(close,far,1.).point([min(255,round(v*2.4)) for v in range(256)]*3)
            photo=ImageChops.screen(photo,glow.resize(photo.size,Image.Resampling.BILINEAR))
        depth_func(0x0201)
        return photo

def make_renderer(cache=None):
    return Renderer(cache or ROOT/'cache')

def render_frame(renderer,frame_index,frame_count,screen,leds,scene_level=1.):
    j,t=cut(frame_index,frame_count)
    return renderer.frame(j,t,screen,leds,scene_level)

def encoder(output,fps):
    return ['gst-launch-1.0','-q','-e','fdsrc','fd=0','!','rawvideoparse','format=rgb',
            'width='+str(WIDTH),'height='+str(HEIGHT),'framerate=%d/1'%fps,'!',
            'videoconvert','n-threads=3','!','video/x-raw,format=I420,colorimetry=bt709','!',
            'x264enc','pass=qual','quantizer=16','speed-preset=veryfast','threads=5',
            'key-int-max='+str(fps),'!','h264parse','!','mp4mux','faststart=true','!',
            'filesink','location='+str(output)]

def render_film(frame_at,output,frames,fps=30,cache=None):
    renderer=make_renderer(cache)
    output=Path(output)
    partial=output.with_name(output.stem+'.partial.mp4')
    try:
        with subprocess.Popen(encoder(partial,fps),stdin=subprocess.PIPE) as enc:
            for i in range(frames):
                image=render_frame(renderer,i,frames,*frame_at(i))
                enc.stdin.write(image.tobytes())
                if i%fps==0:print('Frame %d / %d'%(i,frames),flush=True)
            enc.stdin.close()
            if enc.wait():raise RuntimeError('Video encoder failed')
        partial.replace(output)
    finally:
        if partial.exists():partial.unlink()
    return output
