"""Cut between calibrated camera tracks while playing an actual 30 Hz device take."""
import argparse,json,subprocess,sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent/'rig'))
from game_film import Renderer,encoder
# First frame, camera, travel interval, lens crop interval, aim-height interval (CAD mm).
SHOTS={
'poppy-post':[
    (0,0,.06,.88,1.01,1.07,4,12),
    (62,1,.03,.88,1.16,1.36,28,33),
    (95,2,.10,.88,1.52,1.36,-17,-9),
    (123,3,.13,.97,1.17,1.32,20,28),
    (161,4,.05,.99,1.16,1.26,0,-7),
    (209,5,.04,.96,1.32,1.42,32,36),
    (251,2,.90,.12,1.13,1.19,7,2),
    (303,1,.80,.06,1.34,1.28,30,25),
    (365,3,.08,.90,1.38,1.22,-7,1),
    (404,6,.08,.91,1.12,1.00,9,2)],
'polka-parade':[
    (0,6,.91,.13,1.00,1.17,4,17),
    (51,3,.80,.04,1.23,1.40,23,35),
    (90,4,.06,.85,1.27,1.36,-4,-12),
    (127,5,.91,.12,1.33,1.43,31,36),
    (179,0,.85,.12,1.18,1.26,15,2),
    (221,2,.05,.85,1.13,1.18,2,-2),
    (268,1,.92,.05,1.37,1.43,29,36),
    (325,3,.07,.92,1.29,1.24,9,4),
    (365,5,.04,.83,1.30,1.25,23,18),
    (400,4,.82,.13,1.30,1.19,-7,0),
    (428,0,.85,.08,1.06,.99,8,2)]}
def settings(kind,i,count):
    moves=SHOTS[kind];seg=max(j for j,s in enumerate(moves) if s[0]<=i)
    start,j,a,b,z0,z1,y0,y1=moves[seg]
    end=moves[seg+1][0] if seg+1<len(moves) else count
    t=(i-start)/max(1,end-start-1)
    u=t*t*(3-2*t)
    return j,a+(b-a)*t,(z0+(z1-z0)*u,y0+(y1-y0)*u)
def capture(folder):
    folder=Path(folder)
    frames=json.loads((folder/'frames.json').read_text())
    @lru_cache(2)
    def screen(name):
        v=np.fromfile(folder/(name+'.565'),dtype='<u2').reshape(720,720)
        return Image.fromarray(np.dstack(((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)).astype(np.uint8))
    return frames,screen
def run(kind,take,cache,output,probe):
    deck,screen=capture(take);n=len(deck);rig=Renderer(cache)
    def photo(i):
        j,t,framing=settings(kind,i,n)
        lcd,lights=deck[i]
        settle=min(1.,i/74.)
        ambient=.81-.14*settle*settle*(3-2*settle)
        return rig.frame(j,t,screen(lcd),lights,ambient,framing)
    if probe:
        starts=[s[0] for s in SHOTS[kind]]+[n]
        sheet=Image.new('RGB',(246*4,310*((len(starts)+2)//4)),'#282828')
        for index,(a,b) in enumerate(zip(starts,starts[1:])):
            frame=photo((a+b)//2)
            sheet.paste(frame.resize((246,308),Image.Resampling.LANCZOS),(246*(index%4),310*(index//4)))
        sheet.save(output,quality=90);return
    partial=output.with_name(output.stem+'.partial.mp4')
    with subprocess.Popen(encoder(partial,30),stdin=subprocess.PIPE) as proc:
        for i in range(n):
            proc.stdin.write(photo(i).tobytes())
            if i%60==0:print(kind,i,'/',n,flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
    partial.replace(output)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('game',choices=SHOTS);ap.add_argument('take',type=Path);ap.add_argument('cache',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--probe',action='store_true')
    a=ap.parse_args();run(a.game,a.take,a.cache,a.output,a.probe)
