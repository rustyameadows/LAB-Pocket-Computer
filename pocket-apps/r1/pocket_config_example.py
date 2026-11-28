"""Fill this factory with the Pocket board-support package's initialized drivers."""
from board_port import PocketPort
from board_runtime import run


def start(size, read_pressed_mask, write_display_row, read_clock=None, companion_uart=None,
          read_gauge=None, preview_gray=None, capture_photo=None, capture_dir=None, big_endian=False,
          strip_height=0):
    board = PocketPort(size=size, read_keys=read_pressed_mask, write_row=write_display_row,
                       big_endian=big_endian, clock=read_clock, uart=companion_uart,
                       battery=read_gauge, camera_preview=preview_gray, camera_capture=capture_photo,
                       capture_dir=capture_dir, strip_height=strip_height)
    run(board)
