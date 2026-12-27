import configparser, os, sys
from engine import Engine, core
HERE = os.path.dirname(os.path.abspath(__file__))


class Session:
    """Κρατάει τη λέξη που γράφεται. Το σύστημα δίνει γράμματα και ένα replace(παλιό, νέο)."""

    def __init__(self, user, excluded, enter):
        os.makedirs(user, exist_ok=True)
        self.user, self.cfgfile = user, os.path.join(user, "settings.ini")
        self.cfg = configparser.ConfigParser()
        self.cfg["main"] = {"fix": "1", "suggest": "1", "french": "1", "enter": enter, "excluded": excluded}
        self.cfg.read(self.cfgfile, encoding="utf-8")
        self.save_cfg()
        self.eng = Engine(os.path.join(HERE, "data"), user)
        self.eng.french = self.on("french")
        self.enabled = True
        self.reset()

    def on(self, k):
        return self.cfg["main"].get(k) == "1"

    def flip(self, k):
        self.cfg["main"][k] = "0" if self.on(k) else "1"
        self.eng.french, self.eng.ctx = self.on("french"), 0
        self.save_cfg()

    def save_cfg(self):
        with open(self.cfgfile, "w", encoding="utf-8") as h:
            self.cfg.write(h)

    def excluded(self, name):
        return bool(name) and name.lower() in [x.strip().lower() for x in self.cfg["main"]["excluded"].split(",")]

    def reset(self, dirty=False):
        self.buf = self.prev = self.last = ""
        self.undo, self.dirty = None, dirty

    def char(self, ch, replace):
        """replace(παλιό, νέο) -> True αν έγινε."""
        if ch != " ":
            self.undo = None
            if not self.dirty:
                self.buf += ch
                if len(self.buf) > 60:
                    self.reset(True)
            return
        self.undo = None
        if self.dirty:
            return self.reset()
        if not self.buf:
            self.last = ""
            return
        tok, self.buf = self.buf, ""
        n = self.eng.fix(tok, self.prev) if self.on("fix") else ""
        if n and replace(tok + " ", n + " "):
            self.undo = (tok, n)
        else:
            n = ""
        self.last = n or tok
        self.prev = self.eng.done(self.last)

    def backspace(self, replace):
        """Το Backspace έχει ήδη σβήσει έναν χαρακτήρα."""
        if self.undo:
            (tok, n), self.undo = self.undo, None
            replace(n, tok)
            self.eng.undo(tok)
            self.buf, self.last = tok, ""
        elif self.buf:
            self.buf = self.buf[:-1]
        elif self.last:
            self.buf, self.last = self.last, ""
        else:
            self.reset(self.dirty or bool(self.prev))

    def enter_fix(self):
        if self.on("fix") and self.on("enter") and self.buf and not self.dirty:
            return self.eng.fix(self.buf, self.prev)
        return ""

    def suggestions(self):
        return self.eng.suggest(self.buf, self.prev) if self.buf and self.on("suggest") and not self.dirty else []

    def accept(self, word, replace):
        from engine import split3
        p = split3(self.buf)
        if p and replace(self.buf, p[0] + word):
            self.buf = p[0] + word


def single(user):
    """Να μην τρέχει δύο φορές."""
    import fcntl
    os.makedirs(user, exist_ok=True)
    f = open(os.path.join(user, "lock"), "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Το «Write Correct Always» τρέχει ήδη.")
    return f


def diff(old, new):
    i = 0
    while i < min(len(old), len(new)) and old[i] == new[i]:
        i += 1
    return len(old) - i, new[i:]
