"""Runs on a CircuitPython RP2040 with native USB mass storage."""
import time
import board
import digitalio
import keypad
import neopixel_write
from deck import render

keys = keypad.KeyMatrix(
    row_pins=(board.GP0, board.GP1, board.GP2, board.GP3),
    column_pins=(board.GP4, board.GP5, board.GP6, board.GP7, board.GP8),
    columns_to_anodes=True, interval=.01, debounce_threshold=2)
pixels = digitalio.DigitalInOut(board.GP9)
pixels.switch_to_output(value=False)
dock = digitalio.DigitalInOut(board.GP10)
dock.switch_to_input()
started = time.monotonic()
stable = candidate = dock.value
changed = started
last_press = [-10.0]*20
while True:
    now = time.monotonic()
    observed = dock.value
    if observed != candidate:
        candidate, changed = observed, now
    if stable != candidate and now-changed >= .08:
        stable = candidate
        if stable:
            started = now
    event = keys.events.get()
    while event is not None:
        if event.pressed:
            last_press[event.key_number] = now
            if event.key_number == 17:
                started = now
        event = keys.events.get()
    neopixel_write.neopixel_write(pixels, render(now-started, last_press, now, stable))
    time.sleep(.025)
