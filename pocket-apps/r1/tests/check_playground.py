"""Native GTK smoke test; uses a temporary capture directory and demo inputs."""
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from playground import App, Gtk, Gdk, GLib
from PIL import Image


def spin(seconds=.12):
    context = GLib.MainContext.default()
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        for _ in range(20):
            if not context.pending():
                break
            context.iteration(False)
        time.sleep(.005)


def widgets(root):
    yield root
    child = root.get_first_child()
    while child:
        yield from widgets(child)
        child = child.get_next_sibling()


def pad_tap(window, number):
    item = window.key_buttons[number]
    controllers = item.observe_controllers()
    for index in range(controllers.get_n_items()):
        controller = controllers.get_item(index)
        if isinstance(controller, Gtk.GestureClick):
            controller.emit("pressed", 1, 4.0, 4.0)
            if window.mask & (1 << (number-1)):
                controller.emit("released", 1, 4.0, 4.0)
                assert window.mask == 0
                # Gtk.Button may also emit clicked in this same pointer release.
                item.emit("clicked")
                spin(.02)
                return
    raise AssertionError("No input gesture set the Pocket key")


def verify():
    with tempfile.TemporaryDirectory() as folder:
        args = SimpleNamespace(offline=False, panel=480, app="home", capture_dir=Path(folder), feed=None)
        app = App(args)
        assert app.register(None)
        app.activate()
        window = app.window
        try:
            spin()
            assert window.suite.active is None
            for code, item in window.items.items():
                item.emit("clicked")
                assert window.suite.active == code and item.has_css_class("current")
            window.items["clock"].emit("clicked")
            clock = window.suite.apps["clock"]
            pad_tap(window, 8)
            assert clock.face == 1
            window.key_buttons[8].emit("clicked")  # Keyboard/accessibility activation.
            assert clock.face == 2
            window.home_button.emit("clicked")
            assert window.suite.active is None
            window.items["weather"].emit("clicked")
            camera = window.suite.apps["camera"]
            save = next(w for w in widgets(window) if isinstance(w, Gtk.Button) and w.get_label()=="Save PNG")
            for index,size in enumerate((480,720)):
                window.profile.set_selected(index)
                assert window.canvas.size==size
                window.zoom.set_active(True)
                assert window.screen.actual_size
                save.emit("clicked")
                assert window.last_saved.is_file()
                with Image.open(window.last_saved) as png:
                    assert png.size == (size,size)
                    assert png.convert("RGB").tobytes() == window.surface.panel(size).tobytes()
                window.zoom.set_active(False)
            window.items["camera"].emit("clicked")
            pad_tap(window, 10)
            assert camera.review and camera.saved and camera.saved[0]
            path = window.service.last_file
            assert path.is_file() and path.parent == Path(folder)
            width, height, pixels = window.service.camera_preview()
            with Image.open(path) as captured:
                assert captured.size == (width,height) and captured.convert("L").tobytes() == bytes(pixels)
            before = set(Path(folder).iterdir())
            window.mode.set_selected(1)
            assert not window.service.demo and window.suite.active == "camera"
            pad_tap(window,10)
            assert not window.suite.apps["camera"].review and set(Path(folder).iterdir())==before
            window.items["battery"].emit("clicked")
            assert window.service.battery() is None
            window.items["weather"].emit("clicked")
            assert window.service.weather() is None
            window.mode.set_selected(0)
            assert window.service.demo and window.suite.active=="weather"
            assert window.suite.apps["clock"].face==2 and window.suite.apps["camera"].review
        finally:
            window.close()
            app.quit()
    print("Native GTK: navigation, keypad, panels, pixel-exact PNGs, shutter, offline/restore passed.")


if __name__ == "__main__":
    if Gdk.Display.get_default() is None:
        raise SystemExit("A GTK display is required.")
    verify()
