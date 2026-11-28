"""Breadth-first search over the actual hop rules, retaining shortest solutions."""
from collections import deque
from copy import deepcopy
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
DIRS = {'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}
def solve():
    g={'state':{}}
    exec((ROOT/'src/rules.py').read_text(),g)
    result=[]
    for index,board in enumerate(g['GARDENS']):
        g['enter_route'](index)
        s=g['state']
        queue=deque([(s['at'],0,0,[])])
        seen=set()
        while queue:
            cell,closed,count,route=queue.popleft()
            key=cell,closed,count
            if key in seen: continue
            seen.add(key)
            if board[cell]=='H':
                result.append(route); break
            for name,(dx,dy) in DIRS.items():
                s.update(at=cell,old=cell,closed=closed,letters=count,trail=[],moves=0)
                g['hop'](dx,dy)
                if s['at']!=cell:
                    queue.append((s['at'],s['closed'],s['letters'],route+[name]))
        else:
            raise ValueError('Unsolvable '+g['NAMES'][index])
    return result
if __name__=='__main__':
    print(json.dumps(solve(),indent=1))
