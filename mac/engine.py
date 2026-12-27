"""Write Correct Always - η μηχανή διόρθωσης (ίδια λογική με την έκδοση Windows)."""
import os, re, unicodedata

GR = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]+\Z")
GR2 = re.compile(r"[\u0370-\u03ff]+\Z")
LAT = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿŒœ'\-]+\Z")
SPLIT = re.compile(r"([(\[«`\"'“‘]*)(.*?)([)\]»`\"”’.,!;:?·…]*)\Z", re.S)
TRIPLE = re.compile(r"(.)\1\1")
AUX = re.compile(r"(?:[jnlmt]'|qu'|on )?(ai|as|a|avons|avez|ont|avais|avait|avaient|suis|sommes|êtes|été)\Z")
NOAUX = "cote peine force cause table place charge domicile gauche".split()
VOW = "aeiouyαεηιουω"
KEYPOS = {}
for rows in (("qwertyuiop", "asdfghjkl", "zxcvbnm"), ("·ςερτυθιοπ", "ασδφγηξκλ", "ζχψωβνμ")):
    for r, s in enumerate(rows):
        for i, ch in enumerate(s):
            KEYPOS[ch] = (r, i + r * .5)


def strip(w):
    w = w.replace("œ", "oe").replace("æ", "ae")
    d = unicodedata.normalize("NFD", w)
    return unicodedata.normalize("NFC", "".join(c for c in d if not unicodedata.combining(c))).replace("ς", "σ")


def final(k):
    return k[:-1] + "ς" if k.endswith("σ") else k


def split3(t):
    m = SPLIT.match(t)
    return m.groups() if m and m.group(2) else None


def core(t):
    p = split3(t)
    return p[1] if p else t


def phon(k):
    for a, b in (("ου", "U"), ("αι", "ε"), ("ει", "ι"), ("οι", "ι"), ("υι", "ι")):
        k = k.replace(a, b)
    k = re.sub("([αε])υ", r"\1V", k)
    for a, b in (("η", "ι"), ("υ", "ι"), ("ω", "ο"), ("γκ", "G"), ("γγ", "G")):
        k = k.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", k)


def sub_cost(a, b):
    if a in VOW and b in VOW:
        return 60
    p, q = KEYPOS.get(a), KEYPOS.get(b)
    return 60 if p and q and abs(p[0] - q[0]) <= 1 and abs(p[1] - q[1]) <= 1 else 120


def fr_core(w):
    return re.sub(r"^(jusqu|lorsqu|puisqu|quoiqu|qu|[jldcsnmt])'(?=.)", "", w)


def upfirst(w):
    return w[:1].upper() + w[1:]


class Engine:
    def __init__(self, data, user):
        self.data, self.user = data, user
        self.french, self.ctx = True, 0
        self.my, self.skip, self.count, self.undone = [], set(), {}, {}
        self.el, self.en, self.fr = self._buckets("el_words.txt"), self._buckets("en_words.txt"), self._buckets("fr_words.txt")
        self.eltop, self.elb, self.phons = {}, {}, {}
        for f in self._rows("el_top.txt"):
            z = int(f[2])
            self.eltop.setdefault(f[0], (f[1], z))
            p = self.phons.get(f[3])
            if p is None:
                self.phons[f[3]] = [f[1], z, 0, f[0]]
            elif p[2] == 0 and p[3] != f[0]:
                p[2] = z
            self._add(self.elb, f)
        self.entop, self.enb = self._top("en_top.txt")
        self.frtop, self.frb = self._top("fr_top.txt")
        self.enfix = {f[0]: f[1] for f in self._rows("en_fix.txt")}
        self.frfix = {f[0]: f[1] for f in self._rows("fr_fix.txt")}
        self.frrules = {f[0]: (f[1].split(), f[2]) for f in self._rows("fr_rules.txt")}
        self.rules = {}
        for f in self._rows("rules.txt"):
            self.rules.setdefault(f[0], []).append((f[1].split(), f[2]))
        for l in self._user("my_words.txt"):
            if l and not l.startswith("#"):
                self.my.append(l.lower()); self.skip.add(l.lower())
        for l in self._user("counts.txt"):
            if "\t" in l:
                w, n = l.split("\t"); self.count[w] = int(n)

    # ---- φόρτωση
    def _read(self, f):
        with open(os.path.join(self.data, f), encoding="utf-8-sig") as h:
            return h.read()

    def _rows(self, f):
        return (l.split("\t") for l in self._read(f).split("\n") if "\t" in l)

    def _user(self, f):
        try:
            with open(os.path.join(self.user, f), encoding="utf-8-sig") as h:
                return [l.strip() for l in h]
        except OSError:
            return []

    def _buckets(self, f):
        out = {}
        for part in self._read(f)[1:].split("\n#"):
            p, _, body = part.partition("\n")
            out[p] = "\n" + body.rstrip("\n") + "\n"
        return out

    def _add(self, m, f):
        if len(f[0]) > 1:
            m.setdefault(f[0][:2], []).append((f[0], f[1]))

    def _top(self, f):
        t, b = {}, {}
        for r in self._rows(f):
            t.setdefault(r[0], (r[1], int(r[2])))
            self._add(b, r)
        return t, b

    def find(self, d, k):
        """(διόρθωση, [άλλες μορφές]) ή None αν η λέξη δεν υπάρχει."""
        b = d.get(k[:2])
        i = b.find("\n" + k + "\t") if b else -1
        if i < 0:
            return None
        s = i + len(k) + 2
        f = b[s:b.index("\n", s)].split("\t")
        fix = f[0]
        if len(fix) == 1 and fix < "[":
            n, w = ord(fix) - 65, final(k)
            fix = w[:n] + "άέήίόύώ"["αεηιουω".index(w[n])] + w[n + 1:]
        return fix, f[1].split("|") if len(f) > 1 else []

    # ---- διόρθωση
    def fix(self, t, prev=""):
        p = split3(t)
        if not p:
            return ""
        a, c, z = p[0], p[1].replace("’", "'"), p[2]
        gr = bool(GR.match(c))
        if not gr and not LAT.match(c):
            return ""
        lo = c.lower()
        if lo in self.skip or c[1:] != c[1:].lower():
            return ""
        title = c[0] != lo[0]
        n = self.greek(lo, prev) if gr else self.latin(lo, title, prev)
        if not n:
            return ""
        if title:
            n = upfirst(n)
        return "" if n == c else a + n + z

    def greek(self, w, prev):
        k = strip(w)
        if len(k) < 2:
            return ""
        acc = w != final(k) and w != k
        if not acc and prev:
            for ps, r in self.rules.get(k, ()):
                if prev in ps:
                    return r
        ph = phon(k)
        e = self.phons.get(ph)
        f = self.find(self.el, k)
        if f:
            fx, alts = f
            if not fx or (acc and w in alts):
                return ""
            if k not in self.eltop and len(k) > 3 and e and e[1] >= 400 and e[1] - e[2] >= 50:
                return e[0]
            return "" if fx == w else fx
        if len(k) == 3 and e and e[1] >= 500 and e[1] - e[2] >= 50:
            return e[0]
        if len(k) < 4 or not re.search("[αεηιουω]", k) or TRIPLE.search(k):
            return ""
        if e:
            if e[1] >= 330 and e[1] - e[2] >= 50:
                return e[0]
            if e[1] >= 400:
                return ""
        return self.edit(k, self.eltop, "αβγδεζηθικλμνξοπρστυφχψω", 330)

    def known_en(self, w):
        return "\n" + w + "\n" in self.en.get(w[:2], "")

    def fr_z(self, w):
        return self.frtop.get(strip(fr_core(w)), ("", 0))[1]

    def known_fr(self, w):
        return self.find(self.fr, strip(fr_core(w))) is not None

    def latin(self, w, title, prev):
        asc = re.match(r"[a-z']+\Z", w)
        if not self.french:
            return self.english(w, title) if asc else ""
        if not asc:
            if "-" in w and self.ctx <= 0 and w not in self.frfix and not re.search(r"[^a-z'\-]", w):
                return ""
            return self.fr_fix(w, prev, True)
        if self.ctx > 0:
            n = self.fr_fix(w, prev, True)
            if n or self.known_fr(w) or len(w) < 4 or w in self.entop or self.known_en(w):
                return n
            return self.english(w, title)
        n = self.english(w, title)
        if n or w in self.entop or self.known_en(w) or self.greeklish(w):
            return n
        if self.known_fr(w) or w in self.frfix:
            return self.fr_fix(w, prev, False)
        return "" if self.ctx < 0 or title else self.fr_fix(w, prev, True)

    def english(self, w, title):
        if w in self.enfix:
            return self.enfix[w]
        if w in self.entop:
            d, z = self.entop[w]
            return "" if d == w or len(w) < 4 or self.greeklish(w) or (self.french and self.fr_z(w) > z) else d
        if len(w) < 4 or title or self.known_en(w) or not re.search("[aeiouy]", w) or TRIPLE.search(w) or "'" in w:
            return ""
        if w.endswith("in") and self.known_en(w + "g"):
            return ""
        if self.greeklish(w) or (self.french and self.fr_z(w) >= (550 if self.ctx < 0 else 400)):
            return ""
        return self.edit(w, self.entop, "abcdefghijklmnopqrstuvwxyz", 380)

    def fr_fix(self, w, prev, typos):
        if w in self.frfix:
            return self.frfix[w]
        if "-" in w:
            r = "-".join((self.fr_fix(p, "", False) if len(p) > 1 else "") or p for p in w.split("-"))
            return "" if r == w else r
        c = fr_core(w)
        pre = w[:len(w) - len(c)]
        if "'" in c:
            return ""
        k = strip(c)
        if c in self.frrules and prev and prev in self.frrules[c][0]:
            return pre + self.frrules[c][1]
        if len(k) < 2:
            return ""
        f = self.find(self.fr, k)
        if f:
            fx, alts = f
            if k == c and re.search("[^e]e$", k) and k not in NOAUX and k[:-1] + "é" in alts and AUX.match(prev):
                return pre + k[:-1] + "é"
            if not fx or (k != c and c in alts):
                return ""
            return "" if fx == c else pre + fx
        m = re.match(r"(qu|[jldnsmt])([aeiouyh].{2,})\Z", k) if typos and c == w else None
        if m:
            f = self.find(self.fr, m[2])
            if f:
                return m[1] + "'" + (f[0] or m[2])
        if not typos or len(k) < 4 or not re.search("[aeiouy]", k) or TRIPLE.search(k) or self.greeklish(k):
            return ""
        n = self.edit(k, self.frtop, "abcdefghijklmnopqrstuvwxyz", 380)
        return pre + n if n else ""

    G1 = dict(zip("abvgdezhijklmnoprstufwycq", "αββγδεζηιξκλμνοπρστυφωυκκ"))
    G2 = (("th", "θ"), ("ch", "χ"), ("ps", "ψ"), ("ks", "ξ"), ("ou", "ου"), ("mp", "μπ"), ("nt", "ντ"))

    def greeklish(self, w):
        for a, b in self.G2:
            w = w.replace(a, b)
        for x in "χξ":
            r = "".join(x if c == "x" else self.G1.get(c, c) for c in w)
            for v in (r, r.replace("υ", "ου")):
                if self.phons.get(phon(v), (0, 0))[1] >= 350:
                    return True
        return False

    def edit(self, w, top, abc, minz):
        n = len(w)
        need = 500 if n == 4 else 450 if n == 5 else minz
        best, b1, b2 = "", 0, 0

        def tryit(cand, pen):
            nonlocal best, b1, b2
            e = top.get(cand)
            if not e or e[1] < need or e[0] == best:
                return
            s = e[1] - pen
            if s > b1:
                b2, b1, best = b1, s, e[0]
            elif s > b2:
                b2 = s
        for i, ch in enumerate(w):
            L, R, f = w[:i], w[i + 1:], 0 if i else 120
            tryit(L + R, (20 if i and w[i - 1] == ch else 70) + f)
            if i < n - 1 and ch != w[i + 1]:
                tryit(L + w[i + 1] + ch + w[i + 2:], 20 + f)
            for x in abc:
                if x != ch:
                    tryit(L + x + R, sub_cost(ch, x) + f)
                tryit(L + x + ch + R, (20 if x == ch else 60) + f)
        for x in abc:
            tryit(w + x, 20 if x == w[-1] else 70)
        return best if best and b1 - b2 >= 60 else ""

    # ---- γλώσσα και μάθηση
    def done(self, t):
        """Καλείται όταν τελειώσει μια λέξη. Επιστρέφει το «προηγούμενη λέξη»."""
        w = core(t).lower()
        if self.french and w != "a" and re.match(r"[a-zà-öø-ÿœ'\-]+\Z", w):
            f = 400 if w in self.frfix else self.fr_z(w)
            e = self.entop[w][1] if w in self.entop else 400 if w in self.enfix else 0
            if re.search("[à-öø-ÿœ]", w):
                f, e = max(f, 400), 0
            if max(e, f) >= 300 and abs(e - f) >= 70:
                d = 1 if f > e else -1
                self.ctx = max(-3, min(3, self.ctx + (2 if self.ctx * d < 0 else 1) * d))
        if len(w) >= 4:
            k = strip(w)
            tops = (self.eltop,) if GR2.match(w) else (self.frtop,)
            if w in self.entop or any(k in t2 and t2[k][0].lower() == w for t2 in tops):
                self.count[w] = self.count.get(w, 0) + 1
        return "" if t[-1:] in ".!;?" else w

    def undo(self, t):
        w = core(t).lower()
        self.skip.add(w)
        self.undone[w] = self.undone.get(w, 0) + 1
        if self.undone[w] == 2 and w not in self.my:
            self.my.append(w)
            with open(os.path.join(self.user, "my_words.txt"), "a", encoding="utf-8") as h:
                h.write(w + "\n")

    def save(self):
        with open(os.path.join(self.user, "counts.txt"), "w", encoding="utf-8") as h:
            h.writelines(f"{w}\t{n}\n" for w, n in self.count.items())

    # ---- προτάσεις
    def suggest(self, t, prev=""):
        p = split3(t)
        if not p or p[2]:
            return []
        c = p[1]
        if len(c) < 2:
            return ["à" if c == "a" else "À"] if self.french and self.ctx > 0 and c in "aA" else []
        gr = bool(GR2.match(c))
        if not gr and not re.match(r"[A-Za-zÀ-ÖØ-öø-ÿŒœ']+\Z", c):
            return []
        lo = c.lower(); k = strip(lo)
        fr = not gr and self.french and (k != lo or self.ctx > 0)
        pre = ""
        if fr and fr_core(lo) != lo:
            q = fr_core(lo); pre, k = c[:len(lo) - len(q)], strip(q)
            if len(k) < 2:
                return []
        up, allup = c[0] != lo[0], len(c) > 1 and c == c.upper()
        out, seen = [], {lo}

        def add(w):
            l = w.lower()
            if not w or len(out) >= 5 or (l in seen and not (l == lo and w != lo and not up)):
                return
            seen.add(l)
            if allup:
                w = (strip(l) if gr else l).upper()
            elif up:
                w = upfirst(w)
            if w != c:
                out.append(w)
        fx = core(self.fix(t, prev)) if lo not in self.skip and not allup else ""
        if fx and strip(fx.lower()).startswith(pre.lower() + k):
            add(fx); fx = ""
        if gr:
            f = self.find(self.el, k)
            if f and (k in self.eltop or len(k) <= 3):
                for w in [x for x in f[1] if len(re.findall("[άέήίόύώ]", x)) < 2][:2]:
                    add(w)
        elif fr:
            f = self.find(self.fr, k)
            if f:
                for w in [x for x in [f[0]] + f[1] if x and x != k][:3]:
                    add(pre + w)
        if not pre:
            top = self.eltop if gr else self.frtop if fr else self.entop
            mine = sorted(((n, w) for w, n in self.count.items() if n >= 3 and len(w) > len(k) and strip(w).startswith(k)
                           and (gr or not self.french or fr == (w not in self.entop))), reverse=True)[:2]
            for _, w in mine:
                d = top.get(strip(w))
                add(d[0] if d and d[0].lower() == w else w)
        for w in self.my:
            if strip(w).startswith(k):
                add(w)

        def fill(src, cap, pfx=""):
            for kk, w in src.get(k[:2], ()):
                if len(out) >= cap:
                    break
                if kk.startswith(k):
                    add(pfx + w)
        if gr:
            fill(self.elb, 5)
        elif fr:
            fill(self.frb, 5, pre)
            if not out:
                fill(self.enb, 3)
        else:
            fill(self.enb, 3 if self.french and self.ctx == 0 else 5)
            if self.french and self.ctx == 0:
                fill(self.frb, 5)
        if fx:
            del out[4:]
            add(fx)
        return out
