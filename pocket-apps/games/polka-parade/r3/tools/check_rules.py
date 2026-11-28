"""Find a collision-free marching route through each garden, then replay its exact ticks."""
from pathlib import Path
from collections import deque
import json
ROOT=Path(__file__).resolve().parents[1]
def ns():
    r={'led':lambda k,c:None,'state':{},'pressed':lambda b:False}
    exec((ROOT/'src/rules.py').read_text(),r);r['init']();return r
def solve():
    r=ns();s=r['state'];plans=[]
    for level in range(len(r['NAMES'])):
        r['enter'](level);path=[]
        while s['mode'] not in ('home','finish'):
            line=tuple(s['line']);target=s['baby'] if s['baby']>=0 else r['HOMES'][level]
            q=deque([(line,s['direction'],[])]);seen=set()
            while q:
                body,d,history=q.popleft()
                if body[-1]==target:break
                if (body,d) in seen:continue
                seen.add((body,d))
                for turn in range(4):
                    if (turn+2)%4==d and (path or history):continue
                    dest=r['adjacent'](body[-1],turn)
                    if dest<0 or dest in r['BURRS'][level] or dest in body[1:]:continue
                    nxt=body[1:]+(dest,)
                    q.append((nxt,turn,history+[turn]))
            else:raise AssertionError('No route')
            assert history
            for turn in history:
                r['pressed']=lambda k,turn=turn:k==r['KEYS'][turn]
                r['update']()
                r['pressed']=lambda k:False
                for _ in range(r['PACES'][level]-1):r['update']()
                assert s['mode']!='crash'
            path+=history
        assert s['gathered']==len(r['TARGETS'][level])
        plans.append(path)
    assert s['score']==15 and s['mode']=='finish'
    return plans
def regressions():
    r=ns();s=r['state'];r['enter'](0)
    def run(t,keys=()):
        for i in range(t):
            r['pressed']=lambda k:i==0 and k in keys
            r['update']()
    run(60);assert s['mode']=='ready'
    run(1,['right']);run(1,['up']);run(1,['left'])
    assert s['queue']==[3,2]
    run(1,['start']);frozen=(s['phase'],s['to'])
    run(30);assert (s['phase'],s['to'])==frozen and s['mode']=='pause'
    run(1,['a']);run(10);assert r['head']()==39
    run(13);assert r['head']()==30
    run(13);assert r['head']()==29
    r['enter'](0);s.update(line=[30,31,40,39],direction=3,to=39,mode='play')
    run(13);assert r['head']()==30 and s['mode']=='play'
    s.update(line=[30,31,40,39],direction=0,to=39,phase=0)
    run(1);assert s['reason']=='line' and s['mode']=='crash'
    run(1,['a']);assert s['mode']=='ready' and s['gathered']==0
    r['enter'](1);s.update(line=[21],direction=0,to=21,mode='play');run(1)
    assert s['reason']=='burr' and s['mode']=='crash'
    r['enter'](0);run(1,['left']);run(26);assert s['reason']=='edge' and s['mode']=='crash'
    s.update(line=[20,21,22],level=0,gathered=2);assert r['next_baby']() not in s['line']
if __name__=='__main__':
    plans=solve()
    regressions()
    (ROOT/'cache/solutions.json').write_text(json.dumps(plans))
    print('All 15 home. Route lengths',list(map(len,plans)),'Pause, turns, collisions and retries verified.')
