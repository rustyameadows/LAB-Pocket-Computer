"""Pocket notification center, companion conversation and button keyboard."""
from visual import PAPER, INK, ACCENT, MUTED, RULE, DIM


def clipped(c, text, width, size=1):
    text = str(text).replace("\n", " ")
    if c.measure(text, size) <= width:
        return text
    while text and c.measure(text + "...", size) > width:
        text = text[:-1]
    return text + "..."


def lines(c, text, width, size, bold=False):
    result = []
    def fits(line):
        return c.measure(line, size, bold) <= width
    for paragraph in str(text).split("\n"):
        line = ""
        for word in paragraph.split():
            if line and fits(line + " " + word):
                line += " " + word
                continue
            if line:
                result.append(line)
            line = ""
            if fits(word):
                line = word
            else:
                for char in word:
                    if line and not fits(line + char):
                        result.append(line)
                        line = ""
                    line += char
        result.append(line)
    return result


def peer_status(link, demo):
    if demo:
        return "Loopback"
    return "Online" if link.online else "Offline"


def status_mark(c, right, y, label, online):
    width = c.measure(label) + 12
    c.rect(right - width, y, width, 14, INK if online else RULE)
    c.text(right - width + 6, y + 3, label, ACCENT if online else INK)


class Inbox:
    def __init__(self, services):
        self.services = services
        self.link = services.link
        self.only_unread = False
        self.anchor = None
        self.detail = None
        self.scroll = 0
        self.max_scroll = 0

    def rows(self):
        if self.only_unread:
            return [r for r in self.link.notices if not r["read"]]
        return self.link.notices

    def position(self, rows):
        for i, item in enumerate(rows):
            if item["key"] == self.anchor:
                return i
        return 0

    def input(self, key):
        if self.detail is not None:
            if key == "b":
                self.detail = None
            elif key == "a":
                self.detail["read"] = not self.detail["read"]
                self.detail = None
            elif key == "right":
                if self.detail in self.link.notices:
                    self.link.notices.remove(self.detail)
                self.detail = None
            elif key in ("up", "down"):
                self.scroll = max(0, min(self.max_scroll, self.scroll + (1 if key == "down" else -1)))
            return
        rows = self.rows()
        i = self.position(rows)
        if key == "b":
            self.only_unread = not self.only_unread
            self.anchor = None
        elif rows:
            if key == "up":
                i = max(0, i - 1)
            elif key == "down":
                i = min(len(rows) - 1, i + 1)
            elif key == "a":
                self.detail = rows[i]
                self.detail["read"] = True
                self.scroll = 0
            self.anchor = rows[i]["key"]

    def draw(self, c):
        c.header("Companion", "Notifications")
        if self.detail:
            self._detail(c, self.detail)
            return
        c.rect(12, 47, 216, 42, ACCENT)
        count = "%02d" % self.link.unread()
        c.text(16, 50, count, INK, 4)
        x = 20 + c.measure(count, 4)
        c.text(x, 54, "Unread", INK, 2)
        c.text(x, 74, "Unread only" if self.only_unread else "All notices", INK)
        status_mark(c, 223, 53, peer_status(self.link, self.services.demo), self.link.online)
        rows = self.rows()
        if not rows:
            c.text(12, 116, "No unread items" if self.only_unread else "Inbox empty", INK, 2)
            c.text(12, 145, "B   Show all notices" if self.only_unread else "Companion notices appear here.", MUTED)
        else:
            i = self.position(rows)
            start = max(0, min(i - 1, len(rows) - 3))
            for j, item in enumerate(rows[start:start + 3]):
                y = 96 + j * 39
                active = start + j == i
                fg, secondary = (PAPER, DIM) if active else (INK, MUTED)
                if active:
                    c.rect(12, y, 216, 37, INK)
                else:
                    c.line(12, y + 37, 228, y + 37, RULE, 0.6)
                if not item["read"]:
                    c.disc(18, y + 9.4, 1.9, ACCENT if active else INK)
                c.text(24, y + 4, clipped(c, item["sender"], 147), secondary)
                c.right(223, y + 4, item["time"], secondary)
                c.text(23, y + 15, clipped(c, item["title"], 197, 2), fg, 2)
        c.footer("A Open" if rows else "", "B " + ("Show all" if self.only_unread else "Unread filter"))

    def _detail(self, c, item):
        c.rect(12, 46, 216, 20, ACCENT)
        c.text(16, 52, clipped(c, item["sender"], 157), INK)
        c.right(223, 52, item["time"], INK)
        # Scroll the title with the body so every character of long notices is reachable.
        title = lines(c, item["title"], 205, 2, True)
        body = lines(c, item["body"], 205, 2)
        rows = title + body
        capacity = 5
        self.max_scroll = max(0, len(rows) - capacity)
        self.scroll = min(self.scroll, self.max_scroll)
        y = 74
        for j, line in enumerate(rows[self.scroll:self.scroll + capacity]):
            i = self.scroll + j
            if i == len(title) and j:
                y += 6
            c.text(12, y, line, INK, 2, i < len(title))
            y += 22
        if self.max_scroll:
            track_h = 111
            bar = max(9, track_h * capacity / len(rows))
            c.rect(226, 76, 1, track_h, RULE)
            c.rect(225, 76 + (track_h - bar) * self.scroll / self.max_scroll, 2, bar, INK)
        c.line(12, 192, 228, 192, RULE, 0.6)
        c.text(12, 200, "Right   Dismiss", MUTED)
        if self.max_scroll:
            c.right(228, 200, "Up/down   Scroll", MUTED)
        c.footer("A Mark " + ("unread" if item["read"] else "read"), "B Back")


PRESETS = ("Checking in.", "On my way.", "Received.")
KEYS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,?") + ("SP", "DEL", "OK")


class Comms:
    def __init__(self, services):
        self.services = services
        self.link = services.link
        self.mode = "thread"
        self.preset = 0
        self.cursor = 0
        self.draft = ""
        self.custom = False
        self.history = None
        self.body_page = 0
        self.pages = 1
        self.problem = ""

    def input(self, key):
        messages = self.link.messages
        if self.mode == "thread":
            if key == "a":
                self.mode = "compose"
                self.problem = ""
            elif key == "b":
                self.mode = "link"
            elif messages and key in ("up", "down"):
                i = len(messages) - 1 if self.history is None else min(self.history, len(messages) - 1)
                i = max(0, min(len(messages) - 1, i + (1 if key == "down" else -1)))
                self.history = None if i == len(messages) - 1 else i
                self.body_page = 0
            elif messages and key in ("left", "right"):
                self.body_page = (self.body_page + (1 if key == "right" else -1)) % self.pages
        elif self.mode == "link":
            if key in ("b", "a"):
                self.mode = "thread"
        elif self.mode == "compose":
            if key in ("up", "down"):
                self.preset = (self.preset + (1 if key == "down" else -1)) % 4
            elif key == "a":
                self.problem = ""
                self.custom = self.preset == 3
                if self.custom:
                    self.mode = "keyboard"
                else:
                    self.mode = "confirm"
            elif key == "b":
                self.mode = "thread"
        elif self.mode == "keyboard":
            row, col = self.cursor // 7, self.cursor % 7
            if key == "left":
                self.cursor = row * 7 + (col - 1) % 7
            elif key == "right":
                self.cursor = row * 7 + (col + 1) % 7
            elif key == "up":
                self.cursor = (row - 1) % 6 * 7 + col
            elif key == "down":
                self.cursor = (row + 1) % 6 * 7 + col
            elif key == "b":
                self.mode = "compose"
            elif key == "a":
                token = KEYS[self.cursor]
                if token == "OK":
                    if self.draft.strip():
                        self.mode = "confirm"
                elif token == "DEL":
                    self.draft = self.draft[:-1]
                elif len(self.draft) < 120:
                    self.draft += " " if token == "SP" else token
        elif self.mode == "confirm":
            if key == "b":
                self.problem = ""
                self.mode = "keyboard" if self.custom else "compose"
            elif key == "a":
                body = self.draft if self.custom else PRESETS[self.preset]
                ident = self.link.send(body)
                if ident is None:
                    self.problem = self.link.last_error
                else:
                    if self.custom:
                        self.draft = ""
                    self.mode = "thread"
                    self.history = None
                    self.body_page = 0

    def draw(self, c):
        c.header("Companion", "Comms")
        if self.mode == "thread":
            self._thread(c)
        elif self.mode == "link":
            self._diagnostics(c)
        elif self.mode == "compose":
            c.text(12, 52, "New message", INK, 2)
            for i, body in enumerate(PRESETS + ("Custom text",)):
                y = 78 + i * 32
                if i == self.preset:
                    c.rect(12, y, 216, 28, ACCENT)
                    c.right(222, y + 9, ">", INK)
                else:
                    c.line(12, y + 28, 228, y + 28, RULE, 0.6)
                c.text(18, y + 5, body, INK, 2)
            c.footer("A Choose", "B Thread")
        elif self.mode == "keyboard":
            self._keyboard(c)
        else:
            c.rect(12, 48, 216, 31, ACCENT)
            c.text(17, 59, "To", INK)
            c.text(39, 55, clipped(c, self.link.peer or "Companion", 182, 2), INK, 2)
            body = self.draft if self.custom else PRESETS[self.preset]
            text = lines(c, body, 216, 2)
            size = 2 if len(text) <= 5 else 1
            if size == 1:
                text = lines(c, body, 216, size)
            for j, line in enumerate(text):
                c.text(12, 92 + j * (19 if size == 2 else 11), line, INK, size)
            if self.problem:
                c.text(12, 201, clipped(c, self.problem, 216), INK)
            c.footer("A Send", "B Edit" if self.custom else "B Back")

    def _thread(self, c):
        peer = self.link.peer or "No companion"
        label = peer_status(self.link, self.services.demo)
        c.text(12, 52, clipped(c, peer, 202 - c.measure(label), 2), INK, 2)
        status_mark(c, 228, 53, label, self.link.online)
        rows = self.link.messages
        if not rows:
            c.rect(12, 79, 216, 104, ACCENT)
            c.text(18, 93, "Channel empty", INK, 2)
            c.text(18, 122, "Waiting for a companion.", INK)
        else:
            idx = len(rows) - 1 if self.history is None else min(self.history, len(rows) - 1)
            item = rows[idx]
            bg, fg = (INK, PAPER) if item["out"] else (ACCENT, INK)
            secondary = DIM if item["out"] else INK
            c.rect(12, 79, 216, 115, bg)
            c.text(18, 86, "Outgoing" if item["out"] else "Incoming", secondary)
            c.right(222, 86, item["time"], secondary)
            text = lines(c, item["body"], 202, 2)
            self.pages = (len(text) + 3) // 4
            self.body_page = min(self.body_page, self.pages - 1)
            start = self.body_page * 4
            for j, line in enumerate(text[start:start + 4]):
                c.text(18, 100 + j * 20, line, fg, 2)
            if item["out"]:
                status = item["status"]
                c.text(18, 181, status[:1].upper() + status[1:], ACCENT)
            elif item["sender"] != self.link.peer:
                c.text(18, 181, clipped(c, item["sender"], 126), secondary)
            if self.pages > 1:
                c.right(222, 181, "< %d/%d >" % (self.body_page + 1, self.pages), secondary)
            c.text(12, 201, "Up/down   History" if len(rows) > 1 else "History", MUTED)
            c.right(228, 200, "%02d / %02d" % (idx + 1, len(rows)), INK)
        c.footer("A Write", "B Link")

    def _keyboard(self, c):
        c.rect(12, 47, 216, 44, ACCENT)
        c.text(16, 51, "Custom text", INK)
        c.right(224, 51, "%d/120" % len(self.draft), INK)
        text = lines(c, self.draft + "_", 207, 1)
        for j, line in enumerate(text[-2:]):
            c.text(16, 66 + j * 11, line, INK)
        for i, ch in enumerate(KEYS):
            x = 12 + (i % 7) * 31
            y = 96 + (i // 7) * 19
            selected = i == self.cursor
            if selected:
                c.rect(x, y, 29, 17, INK)
            else:
                c.box(x, y, 29, 17, RULE)
            c.center(x + 14.5, y + 5, ch, ACCENT if selected else INK)
        c.footer("A Type", "B Back")

    def _diagnostics(self, c):
        c.rect(12, 49, 216, 42, ACCENT)
        c.text(16, 54, "Link status", INK)
        c.text(16, 67, peer_status(self.link, self.services.demo), INK, 2)
        values = (("Peer", self.link.peer or "None"), ("Transport", "Local echo" if self.services.demo else "Companion serial"),
                  ("Frames received", str(self.link.rx)), ("Frames sent", str(self.link.tx)), ("Invalid frames", str(self.link.invalid)))
        for j, (label, value) in enumerate(values):
            y = 102 + j * 21
            c.text(12, y, label, MUTED)
            c.right(228, y, clipped(c, value, 128), INK)
            c.line(12, y + 15, 228, y + 15, RULE, 0.6)
        c.footer("B Thread")
