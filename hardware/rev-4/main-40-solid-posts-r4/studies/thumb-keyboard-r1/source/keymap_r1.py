"""Study of 30 debounced key stations. This runs on the host, independently of firmware."""
import json
import string
import sys
from pathlib import Path

ABC = list(string.ascii_lowercase)
NUM = [
    '7', '8', '9', '(', ')', '/',
    '4', '5', '6', '[', ']', '\\',
    '1', '2', '3', '-', '=', '*',
    ',', '0', '.', ';', '+', '_',
    "'", '`',
]
SYMBOL = [
    '&', '*', '(', '(', ')', '?',
    '$', '%', '^', '{', '}', '|',
    '!', '@', '#', '_', '+', '*',
    '<', ')', '>', ':', '+', '_',
    '"', '~',
]
FN, SPACE, BACK, ENTER = range(26,30)
PRINTABLE = ''.join(chr(i) for i in range(32,127))
EXAMPLES = ('hello world', 'Pocket 40', '92277', 'lab-pocket.io', 'led[2] = 0xFF;')

class Keyboard:
    def __init__(self):
        self.numeric=False
        self.down=set()
        self.fn_used=False
        self.buffer=''
        self.presses=0
        self.toggles=0

    def press(self,key):
        if key in self.down:
            return
        self.down.add(key)
        self.presses+=1
        if key==FN:
            self.fn_used=bool(self.down-{FN})
            return
        shift=FN in self.down
        if shift:
            self.fn_used=True
        if key==BACK:
            self.buffer=self.buffer[:-1]
        elif key==ENTER:
            self.buffer+='\n'
        elif key==SPACE:
            self.buffer+=' '
        elif self.numeric:
            self.buffer+=(SYMBOL if shift else NUM)[key]
        else:
            self.buffer+=ABC[key].upper() if shift else ABC[key]

    def release(self,key):
        if key not in self.down:
            return
        self.down.remove(key)
        if key==FN and not self.fn_used:
            self.numeric=not self.numeric
            self.toggles+=1

    def tap(self,key):
        self.press(key)
        self.release(key)

def type_text(value):
    """Use a direct key when available, group consecutive shifted characters and finish in ABC."""
    kb=Keyboard()
    for ch in value:
        if ch in (' ','\n'):
            kb.tap(SPACE if ch==' ' else ENTER)
            continue
        numeric=ch not in string.ascii_letters
        if kb.numeric!=numeric:
            kb.release(FN)
            kb.tap(FN)
        if numeric:
            shifted=ch not in NUM
            station=(SYMBOL if shifted else NUM).index(ch)
        else:
            shifted=ch.isupper()
            station=ABC.index(ch.lower())
        if shifted:
            kb.press(FN)
        else:
            kb.release(FN)
        kb.tap(station)
    kb.release(FN)
    if kb.numeric:
        kb.tap(FN)
    assert kb.buffer==value and not kb.down and not kb.numeric
    return kb

def verify():
    assert len(ABC)==len(NUM)==len(SYMBOL)==26
    assert set(ABC+list(string.ascii_uppercase)+NUM+SYMBOL+[' '])==set(PRINTABLE)
    for a in PRINTABLE:
        for b in PRINTABLE:
            type_text(a+b)
    for numeric in (False,True):
        for station in list(range(FN))+[SPACE,BACK,ENTER]:
            # Test either release order, repeated down events, and a fresh press afterward.
            for release_order in [(station,FN),(FN,station)]:
                kb=Keyboard()
                if numeric:kb.tap(FN)
                kb.buffer='seed'
                kb.press(FN);kb.press(FN);kb.press(station);kb.press(station)
                for key in release_order:kb.release(key)
                kb.release(FN);kb.release(station)
                expected={SPACE:'seed ', BACK:'see', ENTER:'seed\n'}
                if station<FN:
                    expected[station]='seed'+(SYMBOL[station] if numeric else ABC[station].upper())
                assert kb.buffer==expected[station] and kb.numeric==numeric
        kb=Keyboard()
        if numeric:kb.tap(FN)
        # Roll onto Fn while a text key is still down. This is not a solo Fn tap.
        kb.press(0);kb.press(FN);kb.release(0);kb.release(FN)
        assert kb.numeric==numeric and kb.buffer==('7' if numeric else 'a')
        kb.tap(BACK);kb.tap(BACK);assert kb.buffer==''
        kb.tap(0);kb.tap(1);kb.tap(BACK);kb.tap(2);kb.tap(ENTER)
        assert kb.buffer==('79\n' if numeric else 'ac\n')
    results={}
    for example in EXAMPLES:
        kb=type_text(example)
        results[example]={'characters':len(example),'key_downs':kb.presses,'mode_taps':kb.toggles}
    return {'printable_ascii':len(PRINTABLE),'ordered_pairs':len(PRINTABLE)**2,'examples':results,
            'method':'Host simulation of debounced key events. Counts include Fn, coalesce runs of held Shift and return to ABC. No switch bounce, scan timing, user speed or hardware test.'}

if __name__=='__main__':
    result=verify()
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
