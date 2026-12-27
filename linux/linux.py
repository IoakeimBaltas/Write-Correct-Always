#!/usr/bin/env python3
"""Write Correct Always για Linux (X11). Δεν στέλνει τίποτα στο ίντερνετ."""
import collections, ctypes as C, ctypes.util, os, sys, threading, time, tkinter as tk
from Xlib import X, XK, display
from Xlib.ext import record, xtest
from Xlib.protocol import rq
from common import Session, diff, single

# δύο γράμματα ανά κενό πλήκτρο (απλό, με Shift)
PAIRS = "άέ ήί όύ ώς ϊϋ ΐœ àâ çé èê ëî ïô ùû ΆΈ ΉΊ ΌΎ ΏÉ ÀÇ ÈÊ".split()
TERMS = ("code,code - oss,vscodium,cursor,gnome-terminal-server,org.gnome.terminal,org.gnome.ptyxis,konsole,xterm,uxterm,"
         "xfce4-terminal,tilix,terminator,alacritty,kitty,wezterm,foot,keepassxc,bitwarden,1password")
MODS = {XK.XK_Shift_L, XK.XK_Shift_R, XK.XK_Control_L, XK.XK_Control_R, XK.XK_Alt_L, XK.XK_Alt_R, XK.XK_Super_L,
        XK.XK_Super_R, XK.XK_Caps_Lock, XK.XK_Meta_L, XK.XK_Meta_R, XK.XK_Num_Lock, 0xFE03, 0xFE08, 0xFE0A, 0xFE20}
NAV = {XK.XK_Left, XK.XK_Right, XK.XK_Up, XK.XK_Down, XK.XK_Home, XK.XK_End, XK.XK_Page_Up, XK.XK_Page_Down, XK.XK_Delete}
COMB = {0xFE50: "\u0300", 0xFE51: "\u0301", 0xFE52: "\u0302", 0xFE53: "\u0303", 0xFE57: "\u0308", 0xFE5B: "\u0327"}


class XkbState(C.Structure):
    _fields_ = [("group", C.c_ubyte), ("locked_group", C.c_ubyte), ("base_group", C.c_ushort), ("latched_group", C.c_ushort),
                ("mods", C.c_ubyte), ("base_mods", C.c_ubyte), ("latched_mods", C.c_ubyte), ("locked_mods", C.c_ubyte),
                ("compat_state", C.c_ubyte), ("grab_mods", C.c_ubyte), ("compat_grab_mods", C.c_ubyte),
                ("lookup_mods", C.c_ubyte), ("compat_lookup_mods", C.c_ubyte), ("ptr_buttons", C.c_ushort)]


class Keys:
    """Διάταξη πληκτρολογίου μέσω libX11 (δουλεύει με πολλές γλώσσες)."""

    def __init__(self):
        self.x = C.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
        self.k = C.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
        self.x.XOpenDisplay.restype = C.c_void_p
        self.x.XCloseDisplay.argtypes = [C.c_void_p]
        self.x.XkbGetState.argtypes = [C.c_void_p, C.c_uint, C.POINTER(XkbState)]
        self.x.XkbKeycodeToKeysym.argtypes = [C.c_void_p, C.c_ubyte, C.c_int, C.c_int]
        self.x.XkbKeycodeToKeysym.restype = C.c_ulong
        self.lock, self.d = threading.Lock(), None
        self.refresh()

    def refresh(self):
        with self.lock:
            if self.d:
                self.x.XCloseDisplay(self.d)
            self.d = self.x.XOpenDisplay(None)
            self.t = time.time()

    def state(self):
        s = XkbState()
        with self.lock:
            self.x.XkbGetState(self.d, 0x100, C.byref(s))
        return s.group, s.mods

    def sym(self, code, group, level):
        with self.lock:
            s = self.x.XkbKeycodeToKeysym(self.d, code, group, level)
            if not s and group and not self.x.XkbKeycodeToKeysym(self.d, code, group, 0):
                s = self.x.XkbKeycodeToKeysym(self.d, code, 0, level)      # πλήκτρα κοινά σε όλες τις γλώσσες
            return s

    def text(self, sym):
        u = self.k.xkb_keysym_to_utf32(sym)
        return chr(u) if u >= 32 and u != 127 else ""

    def read(self, code):
        g, m = self.state()
        lvl = (1 if m & 1 else 0) + (2 if m & 0x80 else 0)
        s = self.sym(code, g, lvl) or self.sym(code, g, lvl & 1)
        t = self.text(s)
        if t and m & 2 and t.isalpha():
            t = t.swapcase()
        return s, t, m

    def table(self):
        g, _ = self.state()
        out = {}
        for lvl in (0, 1):
            for c in range(8, 256):
                t = self.text(self.sym(c, g, lvl))
                if t:
                    out.setdefault(t, (c, lvl))
        return out


class App:
    def __init__(self):
        self.s = Session(os.path.expanduser("~/.config/write-correct-always"), TERMS, "0")
        self.d, self.rec, self.g = display.Display(), display.Display(), display.Display()
        self.g.set_error_handler(lambda *a: None)
        self.keys = Keys()
        self.q, self.expect = collections.deque(), collections.deque()
        self.dead, self.win, self.blocked, self.items, self.sel, self.grabbed = "", None, False, [], 0, False
        self.job, self.quiet = None, 0
        self.spare()
        self.r, self.w = os.pipe()
        os.set_blocking(self.r, False)
        self.gui()
        threading.Thread(target=self.listen, daemon=True).start()

    # ---- έξτρα γράμματα (ά, é, ς...) σε κενά πλήκτρα, μία φορά, ώστε να γράφονται με κάθε διάταξη
    def spare(self):
        lo = self.d.display.info.min_keycode
        m = self.d.get_keyboard_mapping(lo, 256 - lo)
        n = len(m[0])
        uni = lambda c: ord(c) if ord(c) < 256 else 0x1000000 + ord(c)
        present = {row[0] for row in m}
        free = [lo + i for i, row in enumerate(m) if not any(row)]
        self.used = getattr(self, "used", [])
        for a, b in PAIRS:
            if uni(a) in present:
                continue
            if not free:
                break
            c = free.pop()
            row = ([uni(a), uni(b)] * n)[:n]
            self.d.change_keyboard_mapping(c, [row])
            self.used.append(c)
        self.d.sync()
        self.keys.refresh()

    def cleanup(self):
        self.ungrab()
        n = len(self.d.get_keyboard_mapping(8, 1)[0])
        for c in self.used:
            self.d.change_keyboard_mapping(c, [[0] * n])
        self.d.sync()
        self.s.eng.save()

    # ---- ακρόαση
    def listen(self):
        ctx = self.rec.record_create_context(0, [record.AllClients], [{
            "core_requests": (0, 0), "core_replies": (0, 0), "ext_requests": (0, 0, 0, 0), "ext_replies": (0, 0, 0, 0),
            "delivered_events": (0, 0), "device_events": (X.KeyPress, X.ButtonPress), "errors": (0, 0),
            "client_started": False, "client_died": False}])

        def cb(reply):
            if reply.category != record.FromServer or reply.client_swapped or not reply.data or reply.data[0] < 2:
                return
            data = reply.data
            while data:
                e, data = rq.EventField(None).parse_binary_value(data, self.rec.display, None, None)
                if e.type == X.ButtonPress:
                    self.q.append(("click", e.detail, 0, "", 0))
                elif e.type == X.KeyPress:
                    if self.expect and self.expect[0] == e.detail:
                        self.expect.popleft()
                        continue
                    s, t, m = self.keys.read(e.detail)
                    self.q.append(("key", e.detail, s, t, m))
                else:
                    continue
                os.write(self.w, b"x")
        self.rec.record_enable_context(ctx, cb)

    # ---- γράψιμο
    def press(self, code, shift=False):
        if shift:
            self.expect.append(self.shift)
            xtest.fake_input(self.d, X.KeyPress, self.shift)
        self.expect.append(code)
        xtest.fake_input(self.d, X.KeyPress, code)
        xtest.fake_input(self.d, X.KeyRelease, code)
        if shift:
            xtest.fake_input(self.d, X.KeyRelease, self.shift)

    def replace(self, old, new):
        extra = ""
        for kind, _, s, t, m in list(self.q):        # ό,τι γράφτηκε ήδη παρακάτω
            if kind != "key" or (s in MODS):
                if kind == "click":
                    return False
                continue
            if not t or m & (4 | 8 | 64):
                return False
            extra += t
        if self.dead:
            return False
        n, txt = diff(old + extra, new + extra)
        tab = self.keys.table()
        if any(c not in tab for c in txt):
            self.spare()
            tab = self.keys.table()
            if any(c not in tab for c in txt):
                return False
        _, mods = self.keys.state()
        if mods & (2 | 4 | 8 | 64):
            return False
        self.shift = self.d.keysym_to_keycode(XK.XK_Shift_L)
        if mods & 1:                                  # κρατάς Shift: άφησέ το πρώτα
            for sy in (XK.XK_Shift_L, XK.XK_Shift_R):
                xtest.fake_input(self.d, X.KeyRelease, self.d.keysym_to_keycode(sy))
        bs = self.d.keysym_to_keycode(XK.XK_BackSpace)
        self.expect.clear()
        for _ in range(n):
            self.press(bs)
        for c in txt:
            code, lvl = tab[c]
            self.press(code, lvl == 1)
        self.d.sync()
        return True

    # ---- επεξεργασία
    def pump(self, *_):
        try:
            os.read(self.r, 4096)
        except BlockingIOError:
            pass
        while self.q:
            self.event(*self.q.popleft())

    def active(self):
        try:
            root = self.g.screen().root
            p = root.get_full_property(self.g.intern_atom("_NET_ACTIVE_WINDOW"), X.AnyPropertyType)
            w = self.g.create_resource_object("window", p.value[0]) if p and p.value[0] else None
            return w
        except Exception:
            return None

    def check_window(self):
        w = self.active()
        i = w.id if w else 0
        if i != self.win:
            self.win = i
            self.s.reset()
            self.hide()
            try:
                cls = w.get_wm_class() or ()
            except Exception:
                cls = ()
            self.blocked = any(self.s.excluded(c) for c in cls)
        return not self.blocked

    def event(self, kind, code, sym, t, m):
        if kind == "click":
            if not self.over_popup():
                self.s.reset(); self.hide()
            return
        if sym in MODS:
            return
        if m & 4 and m & 8 and sym in (XK.XK_g, XK.XK_G, 0x7E3, 0x7C3):   # Ctrl+Alt+G (γ/Γ)
            self.s.enabled = not self.s.enabled
            self.s.reset(); self.hide()
            self.notice("Διόρθωση: " + ("ΑΝΟΙΧΤΗ" if self.s.enabled else "ΚΛΕΙΣΤΗ"))
            return
        if not self.s.enabled or not self.check_window():
            return
        if self.items and sym in (XK.XK_Tab, XK.XK_Up, XK.XK_Down, XK.XK_Escape) and not m & (4 | 8 | 64):
            return self.popup_key(sym)
        if m & (4 | 8 | 64):
            self.s.reset(); self.hide()
            return
        if sym in COMB:
            self.dead = COMB[sym]
            return
        if self.dead and t:
            import unicodedata
            c = unicodedata.normalize("NFC", t + self.dead)
            self.dead = ""
            if len(c) == 1:
                t = c
            else:
                self.s.reset(True)
                return
        if sym == XK.XK_BackSpace:
            self.s.backspace(self.replace)
        elif sym in (XK.XK_Return, XK.XK_KP_Enter, XK.XK_Tab, XK.XK_Escape):
            self.s.reset(); self.hide()
            return
        elif sym in NAV:
            self.s.reset(True); self.hide()
            return
        elif t:
            self.s.char(t, self.replace)
        else:
            return
        self.hide() if not self.s.buf else self.later()

    def later(self):
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(90, self.show)

    # ---- προτάσεις
    def gui(self):
        self.root = tk.Tk(className="write-correct-always")
        self.root.withdraw()
        self.pop = tk.Toplevel(self.root)
        self.pop.withdraw()
        self.pop.overrideredirect(True)
        self.pop.attributes("-topmost", True)
        self.rows = []
        for i in range(5):
            l = tk.Label(self.pop, anchor="w", padx=10, pady=3, width=26, fg="#e8eaed", font=("Sans", 11))
            l.bind("<Button-1>", lambda e, i=i: self.accept(i))
            self.rows.append(l)
        self.root.tk.createfilehandler(self.r, tk.READABLE, self.pump)
        self.root.after(300000, self.autosave)
        self.root.after(3000, self.tick)

    def tick(self):
        if not self.q and not self.s.buf:
            self.keys.refresh()
            self.expect.clear()
        self.root.after(3000, self.tick)

    def autosave(self):
        self.s.eng.save()
        self.root.after(300000, self.autosave)

    def over_popup(self):
        if not self.items:
            return False
        x, y = self.root.winfo_pointerxy()
        return 0 <= x - self.pop.winfo_x() < self.pop.winfo_width() and 0 <= y - self.pop.winfo_y() < self.pop.winfo_height()

    def show(self):
        self.job = None
        if self.q:
            return
        self.items, self.sel = self.s.suggestions(), 0
        if not self.items:
            return self.hide()
        self.paint()
        self.pop.update_idletasks()
        w, h = self.pop.winfo_reqwidth(), self.pop.winfo_reqheight()
        try:
            a = self.active()
            geo, pos = a.get_geometry(), a.translate_coords(self.g.screen().root, 0, 0)
            x, y = -pos.x + (geo.width - w) // 2, -pos.y + geo.height - h - 90
        except Exception:
            x, y = (self.root.winfo_screenwidth() - w) // 2, self.root.winfo_screenheight() - h - 120
        self.pop.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.pop.deiconify()
        self.pop.lift()
        self.grab()

    def paint(self):
        for i, l in enumerate(self.rows):
            if i < len(self.items):
                l.config(text=self.items[i] + ("    [Tab]" if i == self.sel else ""), bg="#3c5a99" if i == self.sel else "#202124")
                l.grid(row=i, sticky="ew")
            else:
                l.grid_remove()

    def hide(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.items:
            self.items = []
            self.pop.withdraw()
        self.ungrab()

    GRAB = (XK.XK_Tab, XK.XK_Down, XK.XK_Up, XK.XK_Escape)

    def grab(self):
        if self.grabbed:
            return
        self.grabbed = True
        for s in self.GRAB:
            for m in (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask):
                self.g.screen().root.grab_key(self.g.keysym_to_keycode(s), m, False, X.GrabModeAsync, X.GrabModeAsync)
        self.g.sync()

    def ungrab(self):
        if not self.grabbed:
            return
        self.grabbed = False
        for s in self.GRAB:
            self.g.screen().root.ungrab_key(self.g.keysym_to_keycode(s), X.AnyModifier)
        self.g.ungrab_keyboard(X.CurrentTime)
        self.g.sync()
        while self.g.pending_events():
            self.g.next_event()

    def popup_key(self, sym):
        if sym == XK.XK_Tab:
            self.accept(self.sel)
        elif sym == XK.XK_Escape:
            self.hide()
        else:
            self.sel = max(0, min(len(self.items) - 1, self.sel + (1 if sym == XK.XK_Down else -1)))
            self.paint()

    def accept(self, i):
        w = self.items[i] if i < len(self.items) else ""
        self.hide()
        if w:
            self.s.accept(w, self.replace)

    def notice(self, text):
        n = tk.Toplevel(self.root)
        n.overrideredirect(True)
        n.attributes("-topmost", True)
        tk.Label(n, text=text, bg="#202124", fg="#e8eaed", padx=16, pady=10, font=("Sans", 11)).pack()
        n.update_idletasks()
        n.geometry(f"+{n.winfo_screenwidth() - n.winfo_reqwidth() - 30}+{n.winfo_screenheight() - n.winfo_reqheight() - 80}")
        n.after(2500, n.destroy)

    def run(self):
        import signal
        for sg in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sg, lambda *a: self.root.quit())
        self.notice("Write Correct Always: έτοιμο!\nCtrl+Alt+G για on/off")
        try:
            self.root.mainloop()
        finally:
            self.cleanup()


if __name__ == "__main__":
    if os.environ.get("XDG_SESSION_TYPE") == "wayland":
        print("Προσοχή: τρέχεις Wayland. Το πρόγραμμα βλέπει μόνο εφαρμογές X11 εκεί. Δες το README.", file=sys.stderr)
    keep = single(os.path.expanduser("~/.config/write-correct-always"))
    App().run()
