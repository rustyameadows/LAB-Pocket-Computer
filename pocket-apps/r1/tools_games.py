"""Pocket utilities and arcade games. Shared by the board and playground."""
from visual import PAPER, INK, ACCENT, MUTED, RULE, GRID, DIM, rgb


class Color:
    """An eight-bit RGB editor with the actual RGB565 panel word alongside it."""
    PRESETS = ((225, 255, 18), (255, 84, 39), (0, 177, 255), (255, 255, 255), (0, 0, 0))

    def __init__(self, services):
        self.channels = list(self.PRESETS[0])
        self.selected = 0
        self.step = 16
        self.preset = 0

    def input(self, key):
        if key in ("up", "down"):
            self.selected = (self.selected + (1 if key == "down" else -1)) % 3
        elif key in ("right", "left"):
            delta = self.step if key == "right" else -self.step
            self.channels[self.selected] = max(0, min(255, self.channels[self.selected] + delta))
        elif key == "a":
            self.step = 1 if self.step == 16 else 16
        elif key == "b":
            self.preset = (self.preset + 1) % len(self.PRESETS)
            self.channels = list(self.PRESETS[self.preset])

    def draw(self, c):
        c.header("Utilities", "Color explorer")
        r, g, b = self.channels
        swatch = rgb(r, g, b)
        ink = INK if 299*r + 587*g + 114*b > 137000 else PAPER
        c.rect(12, 49, 216, 76, swatch)
        c.text(19, 56, "sRGB", ink, 1, True)
        c.right(221, 56, "8 bit / channel", ink)
        c.text(18, 77, "#%02X%02X%02X" % (r, g, b), ink, 4)
        c.text(19, 111, "RGB565   0x%04X" % swatch, ink)
        for i, name in enumerate(("Red", "Green", "Blue")):
            top = 134 + i*22
            current = self.selected == i
            if current:
                c.rect(12, top, 216, 20, INK)
            fg = PAPER if current else INK
            c.text(17, top+6, name, fg, 1, current)
            x, w = 59, 127
            pos = x + w*self.channels[i]/255
            c.rect(x, top+9.5, w, 1, GRID if current else RULE)
            c.rect(x, top+9, pos-x, 2, ACCENT if current else MUTED)
            c.disc(pos, top+10, 2.7, ACCENT if current else INK)
            c.right(222, top+5, "%03d" % self.channels[i], fg, 1, True)
        c.text(12, 204, "↑↓ Channel    ←→ Adjust", MUTED)
        c.right(228, 204, "Step %d" % self.step, INK)
        c.footer("A  Precision", "B  Next swatch")


def _clock_time(ms):
    seconds = ms // 1000
    return "%02d:%02d" % (seconds // 60, seconds % 60)


class Timer:
    """A stopwatch and an independent countdown; neither depends on draw cadence."""
    def __init__(self, services):
        self.services = services
        self.mode = 0
        self.elapsed = [0, 0]
        self.started = [None, None]
        self.minutes = 5
        self.laps = []
        self.lap_count = 0

    def _elapsed(self, mode):
        start = self.started[mode]
        return self.elapsed[mode] if start is None else self.elapsed[mode] + self.services.now_ms() - start

    def update(self):
        if self.started[1] is not None and self._elapsed(1) >= self.minutes*60000:
            self.elapsed[1] = self.minutes*60000
            self.started[1] = None

    def input(self, key):
        self.update()
        mode = self.mode
        if key in ("left", "right"):
            self.mode = 1 - mode
        elif key == "a":
            if self.started[mode] is not None:
                self.elapsed[mode] = self._elapsed(mode)
                self.started[mode] = None
            else:
                if mode and self.elapsed[1] >= self.minutes*60000:
                    self.elapsed[1] = 0
                self.started[mode] = self.services.now_ms()
        elif key == "b":
            if mode == 0 and self.started[0] is not None:
                self.lap_count += 1
                self.laps.insert(0, (self.lap_count, self._elapsed(0)))
                if len(self.laps) > 3:
                    self.laps.pop()
            else:
                self.started[mode] = None
                self.elapsed[mode] = 0
                if not mode:
                    self.laps = []
                    self.lap_count = 0
        elif key in ("up", "down") and mode and self.started[1] is None:
            self.minutes = min(99, max(1, self.minutes + (1 if key == "up" else -1)))
            self.elapsed[1] = 0

    def draw(self, c):
        c.header("Utilities", "Chronograph")
        mode = self.mode
        now = self._elapsed(mode)
        value = max(0, self.minutes*60000 - now) if mode else now
        running = self.started[mode] is not None
        status = "Running" if running else ("Finished" if mode and value == 0 else "Paused")
        if now == 0 and not running:
            status = "Ready"
        c.text(12, 50, "←  %s  →" % ("Countdown" if mode else "Stopwatch"), INK, 1, True)
        status_w = c.measure(status) + 12
        c.rect(228-status_w, 46, status_w, 16, ACCENT if running else RULE)
        c.center(228-status_w/2, 50, status, INK)
        stamp = _clock_time(value)
        fraction = ".%02d" % ((value % 1000)//10)
        size = 6
        while size > 1 and c.measure(stamp, size) + c.measure(fraction, 2) + 5 > 216:
            size -= 1
        c.text(10, 71, stamp, INK, size)
        c.text(12 + c.measure(stamp, size), 71+7.3*(size-2), fraction, MUTED, 2)
        phase = (value%1000)//25
        for i in range(41):
            level = 12 if i%10 == 0 else (8 if i%5 == 0 else 4)
            x = 12+i*5.4
            c.rect(x, 137-level, .7, level, MUTED if i%5 == 0 else RULE)
        x = 12+phase*5.4
        c.rect(x-1, 120, 3, 17, INK)
        c.rect(x-2, 120, 5, 3, ACCENT)
        c.rect(12, 137, 216, .6, INK)
        if mode:
            c.text(12, 151, "Duration", MUTED)
            c.right(228, 148, "%d min" % self.minutes, INK, 2)
            c.rect(12, 177, 216, 9, RULE)
            c.rect(12, 177, 216*value/(self.minutes*60000), 9, INK)
            c.text(12, 198, "↑↓  Set duration", MUTED)
        elif self.laps:
            for i, (number, ms) in enumerate(self.laps):
                y = 150+i*21
                c.text(12, y, "Lap %02d" % number, INK, 1, i == 0)
                c.right(228, y, "%s.%02d" % (_clock_time(ms),(ms//10)%100), INK)
                c.rect(12,y+14,216,.5,RULE)
        else:
            c.text(12, 151, "Laps", INK, 1, True)
            c.text(12, 176, "Press B while running to record a lap.", MUTED)
        c.footer("A  " + ("Pause" if running else "Start"),
                 "B  " + ("Lap" if not mode and running else "Reset"))


_SCALE = 1000000


def _fixed(text):
    sign = -1 if text.startswith("-") else 1
    pieces = text.lstrip("-").split(".")
    fraction = (pieces[1] + "000000")[:6] if len(pieces) > 1 else "000000"
    return sign*(int(pieces[0] or "0")*_SCALE + int(fraction))


def _decimal(value):
    whole, fraction = divmod(abs(value), _SCALE)
    result = str(whole)
    if fraction:
        result += "." + ("%06d" % fraction).rstrip("0")
    return ("-" if value < 0 else "") + result


def _rounded(numerator, denominator):
    sign = -1 if (numerator < 0) != (denominator < 0) else 1
    return sign*((abs(numerator) + abs(denominator)//2)//abs(denominator))


class Calculator:
    """Four-function calculator with six fractional digits and integer arithmetic."""
    KEYS = (("C", "+/-", "%", "/"), ("7", "8", "9", "X"), ("4", "5", "6", "-"),
            ("1", "2", "3", "+"), ("0", ".", "DEL", "="))

    def __init__(self, services):
        self.row = 3
        self.column = 0
        self.clear()

    def clear(self):
        self.entry = "0"
        self.acc = 0
        self.op = ""
        self.fresh = True
        self.error = ""
        self.expression = ""

    def calculate(self, left, operator, right):
        if operator == "+":
            return left + right
        if operator == "-":
            return left - right
        if operator == "X":
            return _rounded(left*right, _SCALE)
        if right == 0:
            raise ZeroDivisionError
        return _rounded(left*_SCALE, right)

    def press(self, key):
        if key == "C":
            self.clear()
            return
        if self.error:
            self.clear()
        if key in ("/", "X", "-", "+", "="):
            right = _fixed(self.entry)
            try:
                if self.op and (not self.fresh or key == "="):
                    self.expression = "%s %s %s" % (_decimal(self.acc), self.op, self.entry)
                    right = self.calculate(self.acc, self.op, right)
                    if abs(right) >= 10000000000*_SCALE:
                        raise OverflowError
                    self.entry = _decimal(right)
            except (ZeroDivisionError, OverflowError) as exc:
                self.error = "DIVIDE BY ZERO" if isinstance(exc, ZeroDivisionError) else "OVERFLOW"
                self.op = ""
                self.fresh = True
                return
            self.acc = right
            self.op = "" if key == "=" else key
            if self.op:
                self.expression = self.entry + " " + self.op
            self.fresh = True
        elif key == "DEL":
            self.entry = self.entry[:-1] if not self.fresh else ""
            if self.entry in ("", "-"):
                self.entry = "0"
            self.fresh = False
        elif key == "+/-":
            if _fixed(self.entry):
                self.entry = self.entry[1:] if self.entry.startswith("-") else "-" + self.entry
            self.fresh = False
        elif key == "%":
            self.entry = _decimal(_rounded(_fixed(self.entry), 100))
            self.fresh = False
        else:
            if self.fresh:
                self.entry = "0"
                self.fresh = False
                if not self.op:
                    self.expression = ""
            if key == ".":
                if "." not in self.entry:
                    self.entry += "."
            elif key.isdigit():
                if self.entry == "0":
                    self.entry = key
                elif "." in self.entry:
                    if len(self.entry.split(".")[1]) < 6:
                        self.entry += key
                elif len(self.entry.lstrip("-")) < 10:
                    self.entry += key

    def input(self, key):
        if key in ("up", "down"):
            self.row = (self.row + (1 if key == "down" else -1)) % len(self.KEYS)
        elif key in ("left", "right"):
            self.column = (self.column + (1 if key == "right" else -1)) % 4
        elif key == "a":
            self.press(self.KEYS[self.row][self.column])
        elif key == "b":
            self.press("DEL")

    def draw(self, c):
        c.header("Utilities", "Calculator")
        symbols = {"/": "÷", "X": "×", "-": "−", "+/-": "±", "DEL": "Del"}
        expression = (self.expression or "").replace("X", "×").replace("/", "÷").replace("-", "−")
        while expression and c.measure(expression) > 210:
            expression = expression[1:]
        c.text(12, 48, expression, MUTED)
        content = self.error[:1] + self.error[1:].lower() if self.error else self.entry.replace("-", "−")
        scale = 4
        while scale > 1 and c.measure(content, scale) > 216:
            scale -= 1
        c.right(228, 93-scale*7.4, content, INK, scale)
        for row, names in enumerate(self.KEYS):
            for col, name in enumerate(names):
                x, y = 12+col*54, 99+row*22
                selected = self.row == row and self.column == col
                if selected or col == 3:
                    c.rect(x,y,52,20,ACCENT if selected else INK)
                else:
                    c.rect(x,y,52,.5,RULE)
                label = symbols.get(name,name)
                size = 1 if row == 0 or name == "DEL" else 2
                c.center(x+26, y+(20-size*7.4)/2, label,
                         PAPER if col == 3 and not selected else INK,size,row == 0 or name == "DEL")
        c.footer("A  Enter", "B  Delete")


class Pong:
    """A first-to-five paddle game with edge-trigger controls and fixed time steps."""
    TOP = 80
    BOTTOM = 193
    HALF = 13

    def __init__(self, services):
        self.services = services
        self.reset()

    def reset(self):
        self.points = [0, 0]
        self.round = 0
        self.player = 136
        self.target = self.player
        self.cpu = 136
        self.phase = "serve"
        self.prepare()

    def prepare(self):
        self.x, self.y = 120.0, 136.0
        self.vx = -2.4 if self.round % 2 == 0 else 2.4
        self.vy = (1.2, -1.4, 1.65, -1.1)[self.round % 4]
        self.trail = []
        self.last = self.services.now_ms()
        self.rally = 0
        self.steps = 0

    def input(self, key):
        if key in ("up", "down"):
            delta = 15 if key == "down" else -15
            self.target = max(self.TOP+self.HALF, min(self.BOTTOM-self.HALF, self.target + delta))
            if self.phase == "serve":
                self.player = self.target
        elif key == "a":
            if self.phase == "finished":
                self.reset()
            if self.phase in ("serve", "paused"):
                self.phase = "play"
                self.last = self.services.now_ms()
        elif key == "b":
            if self.phase == "play":
                self.phase = "paused"
            elif self.phase == "paused":
                self.phase = "play"
                self.last = self.services.now_ms()

    def leave(self):
        if self.phase == "play":
            self.phase = "paused"

    def point(self, who):
        self.points[who] += 1
        self.round += 1
        self.phase = "finished" if self.points[who] >= 5 else "serve"
        self.prepare()

    def step(self):
        self.steps += 1
        self.trail.append((int(self.x), int(self.y)))
        if len(self.trail) > 3:
            self.trail.pop(0)
        self.player += max(-4, min(4, self.target-self.player))
        if self.steps % 2 == 0:
            aim = self.y if self.vx > 0 else 136
            self.cpu += max(-2, min(2, int(aim)-self.cpu))
            self.cpu = max(self.TOP+self.HALF, min(self.BOTTOM-self.HALF, self.cpu))
        x = self.x + self.vx
        y = self.y + self.vy
        if y <= self.TOP+3 or y >= self.BOTTOM-3:
            self.vy = -self.vy
            y = max(self.TOP+3, min(self.BOTTOM-3, y))
        paddle = None
        if self.vx < 0 and x <= 26 <= self.x and abs(y-self.player) <= self.HALF+2:
            x, paddle = 26, self.player
        elif self.vx > 0 and x >= 213 >= self.x and abs(y-self.cpu) <= self.HALF+2:
            x, paddle = 213, self.cpu
        if paddle is not None:
            speed = min(4.8, abs(self.vx)+0.22)
            self.vx = speed if self.vx < 0 else -speed
            self.vy = (y-paddle)*0.22
            if abs(self.vy) < .6:
                self.vy = .6 if self.steps % 2 else -.6
            self.rally += 1
        if x < 13 or x > 226:
            self.point(1 if x < 13 else 0)
        else:
            self.x, self.y = x, y

    def update(self):
        if self.phase != "play":
            return
        now = self.services.now_ms()
        # Discard long gaps after leaving the game; simulate at most 150 ms at once.
        self.last = max(self.last, now-150)
        while self.phase == "play" and now-self.last >= 25:
            self.last += 25
            self.step()

    def draw(self, c):
        c.header("Arcade", "Orbit Pong")
        c.text(12, 53, "Player", MUTED)
        c.text(48, 47, "%02d" % self.points[0], INK, 3)
        c.right(228, 53, "CPU", MUTED)
        c.right(199, 47, "%02d" % self.points[1], INK, 3)
        c.rect(12, self.TOP, 216, self.BOTTOM-self.TOP+1, INK)
        c.circle(120, 136.5, 17, GRID, .6)
        for y in range(self.TOP+3, self.BOTTOM-2, 8):
            c.rect(119.75, y, .5, 4, GRID)
        c.rect(20, self.player-self.HALF, 4, 2*self.HALF+1, ACCENT)
        c.rect(216, self.cpu-self.HALF, 4, 2*self.HALF+1, PAPER)
        if self.phase == "play":
            for i, (x, y) in enumerate(self.trail):
                c.disc(x, y, 1+i*.25, GRID if i < 2 else DIM)
            c.disc(self.x,self.y,2.75,PAPER)
        else:
            if self.phase == "finished":
                label = "Match won" if self.points[0] == 5 else "CPU wins"
            else:
                label = "Serve" if self.phase == "serve" else "Paused"
            width = c.measure(label, 2, True)+18
            c.rect(120-width/2, 123, width, 27, ACCENT)
            c.center(120, 129, label, INK, 2, True)
        c.text(12, 202, "First to 5", MUTED)
        c.right(228, 202, "Rally  %02d" % self.rally, INK, 1, True)
        action = {"serve":"A  Serve", "play":"B  Pause", "paused":"A  Resume", "finished":"A  Restart"}
        c.footer("↑↓  Move", action[self.phase])


class Snake:
    """18-by-12 grid chase with buffered turns, growth, wall and body collisions."""
    COLS = 18
    ROWS = 12
    DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

    def __init__(self, services):
        self.services = services
        self.best = 0
        self.reset()

    def reset(self):
        self.body = [(8, 5), (7, 5), (6, 5), (5, 5)]
        self.heading = (1, 0)
        self.turns = []
        self.food = (12, 5)
        self.seed = 23
        self.score = 0
        self.phase = "ready"
        self.last = self.services.now_ms()

    def input(self, key):
        if key in self.DIRECTIONS and self.phase in ("ready", "play"):
            direction = self.DIRECTIONS[key]
            previous = self.turns[-1] if self.turns else self.heading
            if direction != previous and direction != (-previous[0], -previous[1]) and len(self.turns) < 2:
                self.turns.append(direction)
        elif key in ("a", "b"):
            if self.phase == "play":
                self.phase = "paused"
            elif key == "a" or self.phase == "paused":
                if self.phase in ("lost", "won"):
                    self.reset()
                self.phase = "play"
                self.last = self.services.now_ms()

    def leave(self):
        if self.phase == "play":
            self.phase = "paused"

    def place_food(self):
        cells = self.COLS*self.ROWS
        self.seed = (self.seed*73 + 19) % 251
        start = (self.seed*5) % cells
        for offset in range(cells):
            i = (start+offset) % cells
            point = (i % self.COLS, i // self.COLS)
            if point not in self.body:
                self.food = point
                return
        self.food = None
        self.phase = "won"

    def step(self):
        if self.turns:
            self.heading = self.turns.pop(0)
        x = self.body[0][0] + self.heading[0]
        y = self.body[0][1] + self.heading[1]
        point = (x, y)
        grow = point == self.food
        collision = point in self.body and (grow or point != self.body[-1])
        if not (0 <= x < self.COLS and 0 <= y < self.ROWS) or collision:
            self.phase = "lost"
            return
        self.body.insert(0, point)
        if grow:
            self.score += 100
            self.best = max(self.best, self.score)
            self.place_food()
        else:
            self.body.pop()

    def update(self):
        if self.phase != "play":
            return
        now = self.services.now_ms()
        period = max(70, 170 - self.score//100*4)
        self.last = max(self.last, now - 2*period)
        while self.phase == "play" and now-self.last >= period:
            self.last += period
            self.step()

    def draw(self, c):
        c.header("Arcade", "Grid Snake")
        c.text(12, 48, "Score", MUTED)
        c.text(47, 45, "%04d" % self.score, INK, 2)
        c.right(228, 48, "Best   %04d" % self.best, MUTED)
        c.rect(12,65,216,144,INK)
        c.grid(12,65,216,144,12,GRID)
        for index, (x, y) in enumerate(self.body):
            xx, yy = 18+x*12, 71+y*12
            if index:
                px, py = self.body[index-1]
                c.line(xx,yy,18+px*12,71+py*12,ACCENT,7)
            c.disc(xx,yy,4.5,ACCENT)
        xx, yy = 18+self.body[0][0]*12, 71+self.body[0][1]*12
        c.disc(xx,yy,5,PAPER)
        dx, dy = self.heading
        c.disc(xx+2*dx,yy+2*dy,1.1,INK)
        if self.food:
            x, y = self.food
            xx, yy = 18+x*12, 71+y*12
            c.circle(xx,yy,4.5,ACCENT,1)
            c.disc(xx,yy,1.5,PAPER)
        labels = {"ready": "Ready", "paused": "Paused", "lost": "Game over", "won": "Grid clear"}
        if self.phase in labels:
            msg = labels[self.phase]
            width = c.measure(msg,1,True)+12
            c.rect(18,187,width,16,PAPER)
            c.text(24,191,msg,INK,1,True)
        action = {"ready":"A  Start", "play":"B  Pause", "paused":"A  Resume",
                  "lost":"A  Restart", "won":"A  Restart"}
        c.footer("D-pad  Turn", action[self.phase])
