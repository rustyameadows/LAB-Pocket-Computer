from pathlib import Path
import runpy
fw=runpy.run_path(str(Path(__file__).resolve().parents[1]/'firmware/deck.py'))
render,chain=fw['render'],fw['CHAIN']
def brightness(data,i):
    return sum(data[3*i:3*i+3])
hits=[-10.0]*20
assert not any(render(4,hits,4,False))
for key in range(1,21):
    single=hits.copy()
    single[key-1]=5
    data=render(4,single,5,False)
    assert [i for i in range(26) if brightness(data,i)]==[chain.index(key)]
for docked in (False,True):
    frames=[render(i/60,hits,i/60,docked) for i in range(170)]
    for data in frames:
        power=sum(brightness(data,i)*(5 if i<20 else 20)/255 for i in range(26))
        assert power <= (8 if docked else 28)
    rising=[max(range(len(frames)),key=lambda f:brightness(frames[f],chain.index(k))) for k in (18,13,8,3)]
    assert rising==sorted(set(rising))
print('20 key-to-pixel addresses, 2 wave modes, bottom-to-top rise, idle-off and 340 frame budgets passed.')
