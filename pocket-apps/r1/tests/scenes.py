"""Deterministic input sequences used by both renderers and visual review."""
from suite import PocketSuite
from fixture import Fixture

SCENES = ("home","clock","clock-dial","clock-day","weather","weather-forecast","inbox","inbox-detail",
          "comms","comms-echo","battery","battery-history","camera","camera-review","color","timer",
          "timer-countdown","calc","keys","pong","snake","weather-offline","battery-offline",
          "camera-offline","inbox-empty","comms-offline")


def scene(name):
    service=Fixture(not (name.endswith("-offline") or name.endswith("-empty")))
    suite=PocketSuite(service)
    slug=name.split("-")[0]
    suite.open(slug)
    def tap(action):
        suite.press(action)
        suite.update()
    def elapsed(ms):
        service.ms+=ms
        suite.update()
    if name=="clock-dial":tap("right")
    if name=="clock-day":tap("left")
    if name in ("weather-forecast","battery-history"):tap("right")
    if name in ("inbox-detail","camera-review"):tap("a")
    if name=="comms-echo":
        for i in range(3):tap("a")
        elapsed(750)
    if name=="timer":
        tap("a")
        for ms in (1887,2371,6384):
            elapsed(ms)
            tap("b")
        elapsed(54728)
    if name=="timer-countdown":
        tap("right");tap("a");elapsed(15700)
    if name=="calc":
        for key in ("4","8","0","X","1",".","5","="):
            suite.apps["calc"].press(key)
    if name=="keys":
        for mask in (1,0,2,0,64,0,0x00420):
            suite.sample_keys(mask)
    if name=="pong":
        tap("a")
        for i in range(28):elapsed(25)
    if name=="snake":
        tap("a")
        for i in range(4):elapsed(170)
        tap("down")
        for i in range(2):elapsed(166)
        tap("left")
        for i in range(2):elapsed(166)
    return suite
