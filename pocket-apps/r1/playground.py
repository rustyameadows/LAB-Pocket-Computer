#!/usr/bin/python3
"""Interactive native Linux playground for the unmodified Pocket applications."""
import argparse
import json
from pathlib import Path
import sys
import gi
gi.require_version("Gtk","4.0")
gi.require_version("Gsk","4.0")
gi.require_version("Graphene","1.0")
from gi.repository import Gtk, Gdk, Gsk, GLib, Gio, Graphene
from desktop import DesktopServices, Surface
from suite import PocketSuite, CATALOG, ACTIONS, NUMBERS
from visual import Canvas


class Screen(Gtk.Widget):
    def __init__(self):
        super().__init__(hexpand=True,vexpand=True)
        self.set_focusable(True)
        self.texture = None
        self.actual_size = False
        self.set_size_request(240,240)
        self.add_css_class("screen")

    def show_image(self,image):
        self.texture = Gdk.MemoryTexture.new(image.width,image.height,Gdk.MemoryFormat.R8G8B8,
                                             GLib.Bytes.new(image.tobytes()),image.width*3)
        self.queue_draw()

    def do_snapshot(self, snap):
        if self.texture:
            w,h = self.get_width(),self.get_height()
            side = self.texture.get_width()/self.get_scale_factor() if self.actual_size else max(1,min(w-12,h-12))
            area = Graphene.Rect().init((w-side)//2,(h-side)//2,side,side)
            snap.append_texture(self.texture,area)


def label(value, style=None):
    item=Gtk.Label(label=value,xalign=0)
    if style: item.add_css_class(style)
    return item


def btn(title, fn):
    item=Gtk.Button(label=title)
    item.connect("clicked",lambda *_:fn())
    return item


def stack(vertical=False, spacing=0):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)


class Window(Gtk.ApplicationWindow):
    def __init__(self, app, args):
        super().__init__(application=app,title="LAB Pocket · App Playground")
        self.set_default_size(1000,880)
        self.set_size_request(560,520)
        self.add_css_class("bench")
        self.args = args
        self.sessions = {}
        self.mask = 0
        self.last_draw = -1
        self.surface = Surface(args.panel)
        self.canvas = Canvas(self.surface,args.panel)
        self.service,self.suite = self.session(not args.offline)
        self.size = args.panel
        self.last_saved = None
        self.syncing = False
        header = Gtk.HeaderBar()
        title = stack(False,10)
        title.append(label("LAB", "badge")); title.append(label("Pocket Playground","wordmark"))
        header.set_title_widget(title)
        self.set_titlebar(header)
        body = stack()
        self.set_child(body)
        nav = stack(True,2)
        nav.add_css_class("nav")
        nav.set_size_request(178,-1)
        body.append(nav)
        self.home_button = btn("App index",lambda:self.open("home"))
        self.home_button.add_css_class("home")
        nav.append(self.home_button)
        scroll=Gtk.ScrolledWindow(vexpand=True)
        scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        nav.append(scroll)
        listbox=stack(True,2)
        scroll.set_child(listbox)
        self.items = {}
        names={code:name for code,name,_,_ in CATALOG}
        for heading, codes in (("Instruments",("clock","weather","battery","camera")),
                               ("Communication",("inbox","comms")),
                               ("Tools",("color","timer","calc","keys")),
                               ("Games",("pong","snake"))):
            listbox.append(label(heading,"group-heading"))
            for code in codes:
                item=btn(names[code],lambda ident=code:self.open(ident))
                item.get_child().set_xalign(0)
                item.add_css_class("nav-item")
                listbox.append(item)
                self.items[code]=item
        main=stack(True,7)
        main.add_css_class("stage")
        main.set_hexpand(True)
        body.append(main)
        toolbar=self.toolbar=stack(False,6)
        main.append(toolbar)
        self.profile=Gtk.DropDown.new_from_strings(["480 × 480", "720 × 720"])
        self.profile.set_selected(0 if self.size==480 else 1)
        self.profile.set_tooltip_text("Physical panel size for captures")
        self.profile.connect("notify::selected",self.change_panel)
        toolbar.append(self.profile)
        self.mode=Gtk.DropDown.new_from_strings(["Demo inputs","No peripherals"])
        self.mode.set_selected(1 if args.offline else 0)
        self.mode.connect("notify::selected",self.change_mode)
        toolbar.append(self.mode)
        self.zoom=Gtk.ToggleButton(label="1:1")
        self.zoom.set_tooltip_text("Show one panel pixel per display pixel")
        self.zoom.connect("toggled",self.change_zoom)
        toolbar.append(self.zoom)
        toolbar.append(Gtk.Box(hexpand=True))
        toolbar.append(btn("Save PNG",self.save_frame))
        self.screen=Screen()
        self.viewport=Gtk.ScrolledWindow(hexpand=True,vexpand=True)
        self.viewport.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.NEVER)
        self.viewport.set_child(self.screen)
        main.append(self.viewport)
        controls=stack(False,10)
        main.append(controls)
        self.pad=Gtk.Grid(row_spacing=3,column_spacing=3,column_homogeneous=True)
        controls.append(self.pad)
        self.key_buttons={}
        self.pointer_keys=set()
        for n in range(1,21):
            action=ACTIONS.get(n)
            mark={"up":"↑","down":"↓","left":"←","right":"→","select":"SEL","start":"START","a":"A","b":"B"}.get(action,"%02d"%n)
            item=Gtk.Button(label=mark)
            item.set_tooltip_text("Pocket key %02d"%n)
            item.add_css_class("padkey")
            if action: item.add_css_class("mapped")
            touch=Gtk.GestureClick()
            touch.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
            touch.connect("pressed",lambda gesture,*_,number=n:self.pad_down(gesture,number))
            touch.connect("released",lambda *_,number=n:self.pad_up(number))
            touch.connect("cancel",lambda *_,number=n:self.pad_up(number))
            item.add_controller(touch)
            item.connect("clicked",lambda *_,number=n:self.tap(number))
            self.pad.attach(item,(n-1)%5,(n-1)//5,1,1)
            self.key_buttons[n]=item
        legend=stack(True,4)
        legend.set_valign(Gtk.Align.CENTER)
        controls.append(legend)
        legend.append(label("Pocket keypad","eyebrow"))
        legend.append(label("Arrows   Move"))
        legend.append(label("Z / X      A / B"))
        legend.append(label("Esc         App index"))
        self.status=label("","status")
        self.status.set_wrap(True)
        self.status.set_selectable(True)
        main.append(self.status)
        controller=Gtk.EventControllerKey()
        controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        controller.connect("key-pressed",self.keydown)
        controller.connect("key-released",self.keyup)
        self.add_controller(controller)
        self.connect("notify::is-active",lambda *_:self.release_keys() if not self.is_active() else None)
        self.open(args.app)
        self.timer=GLib.timeout_add(24,self.refresh)
        self.connect("close-request",self.close_bench)

    def session(self,demo):
        if demo not in self.sessions:
            service=DesktopServices(demo,self.args.capture_dir)
            if self.args.feed and demo:
                try:
                    with self.args.feed.open("rb") as f:
                        packet=f.read(1025)
                    reading=json.loads(packet)
                    if len(packet)>1024 or reading.get("type")!="weather":
                        raise ValueError("Expected one weather frame of at most 1024 bytes")
                    previous=service.link.rx
                    service.link.feed(packet.rstrip()+b"\n")
                    if service.link.rx==previous:
                        raise ValueError("Invalid weather reading")
                    service.weather_demo=False
                except (OSError,ValueError,AttributeError) as error:
                    raise SystemExit("Weather feed: "+str(error))
            self.sessions[demo]=(service,PocketSuite(service))
        return self.sessions[demo]

    def change_panel(self,*_):
        self.size = (480,720)[self.profile.get_selected()]
        self.surface = Surface(self.size)
        self.canvas = Canvas(self.surface,self.size)
        self.change_zoom()
        self.render()
        self.screen.grab_focus()

    def change_zoom(self,*_):
        actual = self.zoom.get_active()
        policy = Gtk.PolicyType.AUTOMATIC if actual else Gtk.PolicyType.NEVER
        self.viewport.set_policy(policy,policy)
        self.screen.actual_size = actual
        side = self.size // self.screen.get_scale_factor() + 12 if actual else 240
        self.screen.set_size_request(side,side)
        self.screen.queue_draw()
        self.screen.grab_focus()

    def change_mode(self,*_):
        ident=self.suite.active or "home"
        self.release_keys()
        self.service,self.suite=self.session(self.mode.get_selected()==0)
        self.last_saved=self.service.last_file
        self.open(ident)

    def save_frame(self):
        try:
            path=self.service.save_image(self.surface.panel(self.size),"panel-%s-%d"%(self.suite.active or "index",self.size))
            self.last_saved=path
            self.status.set_text("Saved "+str(path))
        except OSError as error:
            self.status.set_text(str(error))
        self.screen.grab_focus()

    def open(self,ident):
        self.release_keys()
        self.suite.open(ident)
        if not self.service.demo:
            status="Peripherals disconnected"
        elif ident=="weather" and not self.service.weather_demo:
            status="Imported weather snapshot"
        else:
            status="Demo peripherals · Local loopback"
        self.status.set_text(status)
        self.render()
        self.screen.grab_focus()

    def release_keys(self):
        self.mask=0
        self.suite.sample_keys(0)
        for item in getattr(self,"key_buttons",{}).values():
            item.remove_css_class("pressed")

    def key(self,number,down):
        before=self.mask
        bit=1<<(number-1)
        self.mask=(self.mask|bit) if down else (self.mask & ~bit)
        if self.mask==before:return
        item=self.key_buttons[number]
        if down: item.add_css_class("pressed")
        else: item.remove_css_class("pressed")
        self.suite.sample_keys(self.mask)
        self.render()

    def pad_down(self,gesture,number):
        self.screen.grab_focus()
        self.pointer_keys.add(number)
        gesture.set_state(Gtk.EventSequenceState.CLAIMED)
        self.key(number,True)

    def pad_up(self,number):
        self.key(number,False)
        GLib.idle_add(self.pointer_keys.discard,number)

    def tap(self,number):
        if number in self.pointer_keys:
            return
        self.key(number,True)
        self.key(number,False)

    keymap={Gdk.KEY_Up:2,Gdk.KEY_Down:7,Gdk.KEY_Left:6,Gdk.KEY_Right:8,
            Gdk.KEY_z:10,Gdk.KEY_x:9,Gdk.KEY_Return:5,Gdk.KEY_Shift_L:4,Gdk.KEY_Shift_R:4}

    def keydown(self,_,key,code,state):
        if key==Gdk.KEY_Escape:
            if self.get_focus() and self.get_focus().is_ancestor(self.toolbar):
                return False
            self.open("home"); return True
        focus=self.get_focus()
        if focus and (focus.is_ancestor(self.toolbar) or
                      (key==Gdk.KEY_Return and isinstance(focus,Gtk.Button))):
            return False
        if state & (Gdk.ModifierType.CONTROL_MASK|Gdk.ModifierType.ALT_MASK|Gdk.ModifierType.SUPER_MASK):
            return False
        number=self.keymap.get(Gdk.keyval_to_lower(key))
        if number:
            self.key(number,True); return True
        return False

    def keyup(self,_,key,code,state):
        number=self.keymap.get(Gdk.keyval_to_lower(key))
        if number:self.key(number,False)

    def render(self):
        self.suite.update()
        self.suite.draw(self.canvas)
        self.screen.show_image(self.surface.panel(self.size))
        for ident,item in list(self.items.items())+[("home",self.home_button)]:
            if ident==(self.suite.active or "home"):item.add_css_class("current")
            else:item.remove_css_class("current")
        if self.last_saved!=self.service.last_file:
            self.last_saved=self.service.last_file
            if self.last_saved:self.status.set_text("Saved "+str(self.last_saved))
        self.last_draw=self.service.now_ms()

    def refresh(self):
        self.suite.sample_keys(self.mask)
        interval=33 if self.suite.active in ("pong","snake","camera","timer") else 180
        if self.service.now_ms()-self.last_draw>=interval:
            self.render()
        else:
            self.suite.update()
        return True

    def close_bench(self,*_):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer=0
        return False


class App(Gtk.Application):
    def __init__(self,args,isolated=True):
        flags=Gio.ApplicationFlags.NON_UNIQUE if isolated else Gio.ApplicationFlags.FLAGS_NONE
        super().__init__(application_id="us.lab.PocketAppPlayground",flags=flags)
        self.args=args
        self.window=None

    def do_activate(self):
        if self.window is None:
            css=Gtk.CssProvider()
            css.load_from_path(str(Path(__file__).with_name("playground.css")))
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            self.window=Window(self,self.args)
        self.window.present()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel",type=int,choices=(480,720),default=720)
    parser.add_argument("--app",choices=["home"]+[row[0] for row in CATALOG],default="home")
    parser.add_argument("--offline",action="store_true")
    parser.add_argument("--capture-dir",type=Path)
    parser.add_argument("--feed",type=Path,help="validated companion weather frame to use in the demo session")
    sys.exit(App(parser.parse_args(),isolated=len(sys.argv)>1).run([sys.argv[0]]))
