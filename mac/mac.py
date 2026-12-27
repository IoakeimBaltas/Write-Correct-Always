#!/usr/bin/env python3
"""Write Correct Always για macOS. Δεν στέλνει τίποτα στο ίντερνετ.
Σε πεδία κωδικών το macOS (Secure Input) δεν δείχνει τα πλήκτρα σε κανένα πρόγραμμα."""
import os
import unicodedata
import objc
import Quartz as Q
from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory, NSBackingStoreBuffered, NSColor, NSEvent,
                    NSFont, NSMenu, NSMenuItem, NSPanel, NSScreen, NSStatusBar, NSTextField, NSVariableStatusItemLength,
                    NSWorkspace)
from Foundation import NSMakeRect, NSObject, NSTimer
from ApplicationServices import (AXIsProcessTrustedWithOptions, AXUIElementCopyAttributeValue,
                                 AXUIElementCopyParameterizedAttributeValue, AXUIElementCreateSystemWide, AXValueGetValue)
from common import Session, diff, single

USER = os.path.expanduser("~/Library/Application Support/WriteCorrectAlways")
MAGIC = 0x67726166
TERMS = ("com.microsoft.vscode,com.todesktop.230313mzl4w4u92,com.apple.terminal,com.googlecode.iterm2,com.apple.dt.xcode,"
         "net.kovidgoyal.kitty,org.alacritty,com.github.wez.wezterm,com.mitchellh.ghostty,com.1password.1password,"
         "com.bitwarden.desktop,org.keepassxc.keepassxc")
BACK, TAB, RET, ENTER, ESC, DOWN, UP, FDEL, K_T, K_SEMI = 51, 48, 36, 76, 53, 125, 126, 117, 17, 41
NAV = {123, 124, 125, 126, 115, 119, 116, 121, FDEL}


class App:
    def __init__(self):
        self.s = Session(USER, TERMS, "1")
        self.items, self.sel, self.timer, self.dead, self.front, self.blocked = [], 0, None, "", None, False

    # ---- γράψιμο
    def post(self, code, text=None):
        for down in (True, False):
            e = Q.CGEventCreateKeyboardEvent(None, code, down)
            Q.CGEventSetFlags(e, 0)
            Q.CGEventSetIntegerValueField(e, Q.kCGEventSourceUserData, MAGIC)
            if text is not None:
                Q.CGEventKeyboardSetUnicodeString(e, len(text), text)
            Q.CGEventPost(Q.kCGSessionEventTap, e)

    def replace(self, old, new):
        n, txt = diff(old, new)
        for _ in range(n):
            self.post(BACK)
        for c in txt:
            self.post(0, c)
        return True

    # ---- κάθε πλήκτρο περνάει από εδώ ΠΡΙΝ φτάσει στην εφαρμογή. True = το κρατάμε εμείς
    def key(self, code, flags, text):
        cmd = flags & (Q.kCGEventFlagMaskCommand | Q.kCGEventFlagMaskControl)
        if code == K_T and flags & Q.kCGEventFlagMaskControl and flags & Q.kCGEventFlagMaskAlternate:
            self.toggle()
            return True
        if not self.s.enabled or not self.check_app():
            return False
        if self.items and not cmd and code in (TAB, UP, DOWN, ESC):
            if code == TAB:
                w = self.items[self.sel]
                self.hide()
                self.s.accept(w, self.replace)
            elif code == ESC:
                self.hide()
            else:
                self.sel = max(0, min(len(self.items) - 1, self.sel + (1 if code == DOWN else -1)))
                self.draw()
            return True
        if cmd:
            self.s.reset()
            self.hide()
            return False
        swallow = []
        if code == BACK:
            self.dead = ""

            def undo(old, new):                      # το κενό δεν έχει σβηστεί ακόμη
                swallow.append(1)
                return self.replace(old + " ", new)
            self.s.backspace(undo)
        elif code in (RET, ENTER):
            n = self.s.enter_fix()
            if n:
                self.replace(self.s.buf, n)
                self.post(code)
                swallow.append(1)
            self.s.reset()
        elif code in (TAB, ESC):
            self.s.reset()
        elif code in NAV:
            self.s.reset(True)
        elif not text:                               # νεκρό πλήκτρο (τόνος)
            self.dead = "\u0308" if flags & Q.kCGEventFlagMaskShift else "\u0301"
            if code != K_SEMI:
                self.s.reset(True)
            return False
        elif ord(text[0]) >= 32 and not 0xF700 <= ord(text[0]) <= 0xF8FF:
            if self.dead:
                c = unicodedata.normalize("NFC", text + self.dead)
                self.dead = ""
                if len(c) == 1 and "\u0370" <= c <= "\u03ff":
                    text = c
                elif len(text) == 1:
                    self.s.reset(True)

            def on_space(old, new):                  # το κενό δεν έχει γραφτεί ακόμη
                swallow.append(1)
                return self.replace(old[:-1], new)
            for c in text:
                self.s.char(c, on_space)
        self.hide()
        if self.s.buf:
            self.later()
        return bool(swallow)

    def check_app(self):
        a = NSWorkspace.sharedWorkspace().frontmostApplication()
        b = str(a.bundleIdentifier() or "") if a else ""
        if b != self.front:
            self.front, self.blocked = b, self.s.excluded(b)
            self.s.reset()
            self.hide()
        return not self.blocked

    def click(self):
        self.s.reset()
        self.hide()

    def toggle(self):
        self.s.enabled = not self.s.enabled
        self.s.reset()
        self.hide()
        self.refresh()

    # ---- προτάσεις
    def later(self):
        self.timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.09, False, lambda t: self.show())

    def hide(self):
        if self.timer:
            self.timer.invalidate()
            self.timer = None
        if self.items:
            self.items = []
            self.panel.orderOut_(None)

    def show(self):
        self.timer = None
        self.items, self.sel = self.s.suggestions(), 0
        if self.items:
            self.draw()

    def caret(self):
        """Κάτω άκρη του κέρσορα σε συντεταγμένες Cocoa· αλλιώς δίπλα στο ποντίκι."""
        try:
            _, el = AXUIElementCopyAttributeValue(AXUIElementCreateSystemWide(), "AXFocusedUIElement", None)
            _, rng = AXUIElementCopyAttributeValue(el, "AXSelectedTextRange", None)
            _, box = AXUIElementCopyParameterizedAttributeValue(el, "AXBoundsForRange", rng, None)
            ok, r = AXValueGetValue(box, 3, None)
            if ok and r.size.height > 0:
                return r.origin.x, NSScreen.screens()[0].frame().size.height - r.origin.y - r.size.height
        except Exception:
            pass
        p = NSEvent.mouseLocation()
        return p.x, p.y - 20

    def draw(self):
        h, w = 24, 250
        n = len(self.items)
        for i, l in enumerate(self.labels):
            l.setHidden_(i >= n)
            if i < n:
                l.setStringValue_("  " + self.items[i] + ("    [Tab]" if i == self.sel else ""))
                l.setFrame_(NSMakeRect(0, (n - 1 - i) * h, w, h))
                l.setBackgroundColor_(self.hi if i == self.sel else self.lo)
        x, y = self.caret()
        y -= n * h + 6
        self.panel.setFrame_display_(NSMakeRect(x, y if y > 0 else y + n * h + 40, w, n * h), True)
        self.panel.orderFrontRegardless()

    def build(self):
        self.lo = NSColor.colorWithCalibratedRed_green_blue_alpha_(.125, .13, .14, 1)
        self.hi = NSColor.colorWithCalibratedRed_green_blue_alpha_(.235, .35, .6, 1)
        # 128 = nonactivating panel: δεν παίρνει την εστίαση από την εφαρμογή
        self.panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(NSMakeRect(0, 0, 250, 120), 128, NSBackingStoreBuffered, False)
        self.panel.setLevel_(101)
        self.panel.setHidesOnDeactivate_(False)
        self.panel.setIgnoresMouseEvents_(True)
        self.panel.setCollectionBehavior_(1 | 256)
        self.labels = []
        for _ in range(5):
            l = NSTextField.alloc().initWithFrame_(NSMakeRect(0, 0, 250, 24))
            l.setEditable_(False), l.setBordered_(False), l.setDrawsBackground_(True)
            l.setTextColor_(NSColor.whiteColor()), l.setFont_(NSFont.systemFontOfSize_(14))
            self.panel.contentView().addSubview_(l)
            self.labels.append(l)
        self.target = Menu.alloc().init()
        self.target.app = self
        self.bar = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
        m, self.entries = NSMenu.alloc().init(), {}
        m.setAutoenablesItems_(False)
        for title, sel in (("Ενεργό (Ctrl+Option+T)", "toggle:"), ("Αυτόματη διόρθωση και τόνοι", "fix:"),
                           ("Προτάσεις λέξεων", "suggest:"), ("Γαλλικά", "french:"), ("Έξοδος", "quit:")):
            i = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(title, sel, "")
            i.setTarget_(self.target)
            m.addItem_(i)
            self.entries[sel] = i
        self.bar.setMenu_(m)
        self.refresh()

    def refresh(self):
        self.bar.button().setTitle_("ά✓" if self.s.enabled else "ά✗")
        for sel, on in (("toggle:", self.s.enabled), ("fix:", self.s.on("fix")), ("suggest:", self.s.on("suggest")), ("french:", self.s.on("french"))):
            self.entries[sel].setState_(1 if on else 0)

    # ---- σύνδεση με το σύστημα
    def tapped(self, proxy, kind, event, _):
        try:
            if kind in (Q.kCGEventTapDisabledByTimeout, Q.kCGEventTapDisabledByUserInput):
                Q.CGEventTapEnable(self.tap, True)
                return event
            if kind != Q.kCGEventKeyDown:
                self.click()
                return event
            if Q.CGEventGetIntegerValueField(event, Q.kCGEventSourceUserData) == MAGIC:
                return event
            code = Q.CGEventGetIntegerValueField(event, Q.kCGKeyboardEventKeycode)
            _, text = Q.CGEventKeyboardGetUnicodeString(event, 8, None, None)
            return None if self.key(code, Q.CGEventGetFlags(event), text or "") else event
        except Exception:
            import traceback
            traceback.print_exc()
            self.s.reset(True)
            return event

    def run(self):
        app = NSApplication.sharedApplication()
        app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        AXIsProcessTrustedWithOptions({"AXTrustedCheckOptionPrompt": True})
        self.build()
        self.tap = None
        self.connect()
        NSTimer.scheduledTimerWithTimeInterval_repeats_block_(5, True, lambda t: self.connect())
        NSTimer.scheduledTimerWithTimeInterval_repeats_block_(300, True, lambda t: self.s.eng.save())
        app.run()

    def connect(self):
        """Ξαναδοκιμάζει κάθε 5 δευτερόλεπτα μέχρι να δοθεί η άδεια Προσβασιμότητας."""
        if self.tap:
            return
        mask = sum(1 << k for k in (Q.kCGEventKeyDown, Q.kCGEventLeftMouseDown, Q.kCGEventRightMouseDown))
        self.tap = Q.CGEventTapCreate(Q.kCGSessionEventTap, Q.kCGHeadInsertEventTap, Q.kCGEventTapOptionDefault, mask, self.tapped, None)
        if not self.tap:
            self.bar.button().setTitle_("ά!")
            return
        src = Q.CFMachPortCreateRunLoopSource(None, self.tap, 0)
        Q.CFRunLoopAddSource(Q.CFRunLoopGetMain(), src, Q.kCFRunLoopCommonModes)
        Q.CGEventTapEnable(self.tap, True)
        self.refresh()


class Menu(NSObject):
    def toggle_(self, _):
        self.app.toggle()

    def fix_(self, _):
        self.app.s.flip("fix"); self.app.refresh()

    def suggest_(self, _):
        self.app.s.flip("suggest"); self.app.hide(); self.app.refresh()

    def french_(self, _):
        self.app.s.flip("french"); self.app.refresh()

    def quit_(self, _):
        self.app.s.eng.save()
        NSApplication.sharedApplication().terminate_(None)


if __name__ == "__main__":
    keep = single(USER)
    App().run()
