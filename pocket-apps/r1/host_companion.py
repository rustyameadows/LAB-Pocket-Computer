#!/usr/bin/env python3
"""Send, receive and acknowledge Pocket Companion frames over a Linux serial port."""
import argparse
import fcntl
import json
import os
import select
import sys
import termios
import time
import tty

from companion import Companion, MAX_LINE, _reading


def now_ms():
    return time.monotonic_ns() // 1000000


class SerialPort:
    def __init__(self, path, baud):
        self.path = path
        self.baud = baud
        self.fd = None
        self.original = None
        self.exclusive = False

    def __enter__(self):
        self.fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            fcntl.ioctl(self.fd, termios.TIOCEXCL)
            self.exclusive = True
            self.original = termios.tcgetattr(self.fd)
            tty.setraw(self.fd, termios.TCSANOW)
            settings = termios.tcgetattr(self.fd)
            speed = getattr(termios, "B" + str(self.baud))
            settings[4] = settings[5] = speed
            termios.tcsetattr(self.fd, termios.TCSANOW, settings)
        except BaseException:
            self.close()
            raise
        return self

    def write(self, data):
        if not select.select([], [self.fd], [], 1.0)[1]:
            raise OSError("Serial output timed out")
        return os.write(self.fd, data)

    def poll(self, link, seconds=0.15):
        if select.select([self.fd], [], [], seconds)[0]:
            data = os.read(self.fd, 2048)
            if not data:
                raise OSError("Serial device disconnected")
            link.feed(data)
        link.tick()

    def close(self):
        if self.fd is None:
            return
        try:
            if self.original is not None:
                try:
                    termios.tcsetattr(self.fd, termios.TCSANOW, self.original)
                except (OSError, termios.error):
                    pass
            if self.exclusive:
                try:
                    fcntl.ioctl(self.fd, termios.TIOCNXCL)
                except OSError:
                    pass
        finally:
            os.close(self.fd)
            self.fd = None

    def __exit__(self, *_):
        self.close()


class HostLink(Companion):
    def __init__(self, writer, name, listening):
        super().__init__(now_ms, writer=writer, name=name)
        self.listening = listening
        self.ack = None

    def _receive(self, packet):
        accepted = super()._receive(packet)
        if accepted and packet.get("type") == "ack":
            self.ack = packet["id"]
        if accepted and self.listening and packet.get("type") in ("msg", "notice", "weather"):
            print(json.dumps(packet, ensure_ascii=True), flush=True)
        return accepted


def frame_for(args):
    if not 1 <= len(args.name.strip()) <= 24:
        raise ValueError("Sender name must contain 1–24 characters")
    if args.action == "listen":
        return None
    if args.action == "weather":
        if args.file == "-":
            contents = sys.stdin.buffer.read(4097)
        else:
            with open(args.file, "rb") as file:
                contents = file.read(4097)
        if len(contents) > 4096:
            raise ValueError("Weather input exceeds 4096 bytes")
        payload = json.loads(contents)
        if isinstance(payload, dict) and payload.get("type") == "weather":
            payload = payload.get("data")
        reading = _reading(payload)
        if reading is None:
            raise ValueError("Invalid weather data fields")
        frame = {"type": "weather", "data": reading}
    else:
        limit = 120 if args.action == "send" else 200
        if not 1 <= len(args.body.strip()) <= limit:
            raise ValueError("Message must contain 1–%d characters" % limit)
        frame = {"type": "msg" if args.action == "send" else "notice", "sender": args.name,
                 "body": args.body, "time": time.strftime("%H:%M")}
        if args.action == "notice":
            if not 1 <= len(args.title.strip()) <= 64:
                raise ValueError("Notification title must contain 1–64 characters")
            frame["title"] = args.title
    frame["v"] = 1
    frame["id"] = "host-" + os.urandom(8).hex()
    if len(json.dumps(frame).encode("utf-8")) > MAX_LINE:
        raise ValueError("Encoded frame exceeds companion line limit")
    return frame


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", required=True, help="Companion serial port, e.g. /dev/ttyACM0")
    p.add_argument("--baud", type=int, choices=(9600, 115200, 460800, 921600), default=115200)
    p.add_argument("--name", default="Field desk", help="Sender name shown by the Pocket")
    p.add_argument("--timeout", type=float, default=6.0, help="Handshake and delivery timeout in seconds")
    subs = p.add_subparsers(dest="action", required=True)
    subs.add_parser("send").add_argument("body")
    n = subs.add_parser("notice")
    n.add_argument("title")
    n.add_argument("body")
    subs.add_parser("weather").add_argument("file", help="JSON file or - to read stdin")
    subs.add_parser("listen").add_argument("--seconds", type=float, help="Stop after this duration")
    args = p.parse_args()
    if not 0 < args.timeout <= 60 or (args.action == "listen" and args.seconds is not None and not 0 < args.seconds):
        p.error("Durations must be positive; timeout is limited to 60 seconds")
    try:
        frame = frame_for(args)
        with SerialPort(args.port, args.baud) as port:
            link = HostLink(port.write, args.name, args.action == "listen")
            link.tick()
            deadline = time.monotonic() + args.timeout
            while not link.peer:
                if time.monotonic() >= deadline:
                    raise OSError("Pocket did not answer the Companion handshake")
                port.poll(link)
            if frame is None:
                end = None if args.seconds is None else time.monotonic() + args.seconds
                print("Listening to " + link.peer, file=sys.stderr, flush=True)
                while end is None or time.monotonic() < end:
                    port.poll(link)
            else:
                if not link._write(frame):
                    raise OSError(link.last_error or "Serial send failed")
                deadline = time.monotonic() + args.timeout
                while link.ack != frame["id"]:
                    if time.monotonic() >= deadline:
                        raise OSError("Frame sent; no Pocket acknowledgment")
                    port.poll(link)
                print(f"{link.peer} acknowledged {frame['type']} {frame['id']}")
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, termios.error) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
