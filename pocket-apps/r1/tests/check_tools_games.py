"""Run these mechanics checks with r1 on PYTHONPATH or MICROPYPATH."""
from tools_games import Calculator, Color, Pong, Snake, Timer


class Clock:
    t = 0

    def now_ms(self):
        return self.t


def calculator():
    c = Calculator(Clock())
    for keys, expected in [
        (("1", ".", "5", "+", "2", ".", "5", "="), "4"),
        (("2", "/", "3", "="), "0.666667"),
        (("9", "+/-", "X", "4", "="), "-36"),
        (("1", "2", "5", "%"), "1.25"),
        (("7", "+", "X", "6", "="), "42"),
    ]:
        c.clear()
        for key in keys:
            c.press(key)
        assert c.entry == expected
    c.clear()
    c.input("a")  # Initial selection is 1.
    c.input("right")
    c.input("a")
    assert c.entry == "12"
    c.input("b")
    assert c.entry == "1"
    for key in ("/", "0", "="):
        c.press(key)
    assert c.error == "DIVIDE BY ZERO"
    c.press("7")
    assert c.entry == "7" and not c.error
    c.clear()
    for key in "9999999999":
        c.press(key)
    for key in ("+", "1", "="):
        c.press(key)
    assert c.error == "OVERFLOW"


def color():
    c = Color(Clock())
    c.input("a")
    assert c.step == 1
    c.input("right")
    assert c.channels[0] == 226
    c.input("down")
    c.input("right")
    assert c.channels[1] == 255  # clamp
    c.input("b")
    assert c.channels == [255, 84, 39]
    c.input("down")
    for _ in range(80):
        c.input("left")
    assert c.channels[2] == 0


def timer():
    clock = Clock()
    t = Timer(clock)
    t.input("a")
    clock.t = 2300
    t.input("b")
    assert t.laps[0] == (1, 2300)
    t.input("right")
    for _ in range(4):
        t.input("down")
    assert t.minutes == 1
    t.input("a")
    clock.t += 60007
    t.update()
    assert t._elapsed(1) == 60000 and t.started[1] is None
    t.input("a")
    clock.t += 807
    t.input("a")
    assert t._elapsed(1) == 807
    t.input("left")
    t.input("a")
    assert t._elapsed(0) == clock.t
    t.input("b")
    assert t._elapsed(0) == 0 and not t.laps


def pong():
    clock = Clock()
    p = Pong(clock)
    p.input("a")
    clock.t += 25
    p.update()
    assert p.x < 120
    p.leave()
    clock.t += 100000
    p.update()
    assert p.phase == "paused"
    p.input("a")
    x = p.x
    p.update()
    assert p.x == x
    p.x, p.y, p.vx, p.vy = 27, p.player, -3, 0
    p.step()
    assert p.vx > 0 and p.rally == 1
    for _ in range(5):
        p.x, p.y, p.vx, p.vy = 226, p.TOP+4, 3, 0
        p.step()
    assert p.points == [5, 0] and p.phase == "finished"
    p.input("a")
    assert p.points == [0, 0] and p.phase == "play"


def snake():
    clock = Clock()
    s = Snake(clock)
    s.input("left")
    assert not s.turns
    s.input("a")
    for _ in range(4):
        clock.t += 170
        s.update()
    assert s.score == 100 and len(s.body) == 5 and s.food not in s.body
    s.leave()
    assert s.phase == "paused"
    s.input("a")
    s.input("down")
    s.input("left")
    for _ in range(2):
        clock.t += 166
        s.update()
    assert s.body[0] == (11, 6)
    s.input("up")
    clock.t += 166
    s.update()
    assert s.phase == "lost"
    s.input("a")
    assert s.best == 100 and s.score == 0 and s.phase == "play"
    s.body = [(s.COLS-1, 1)]
    s.step()
    assert s.phase == "lost"


if __name__ == "__main__":
    for test in (calculator, color, timer, pong, snake):
        test()
        print(test.__name__, "ok")
