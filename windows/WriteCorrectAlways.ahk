#Requires AutoHotkey v2.0
#SingleInstance Force
#MaxThreadsPerHotkey 1
; ============================================================
;  Write Correct Always - τόνοι, διόρθωση και προτάσεις (Ελληνικά/Αγγλικά/Γαλλικά)
;  Ctrl+Alt+T : on/off      Backspace αμέσως μετά : αναίρεση
;  Τρέχει μόνο στον υπολογιστή σου. Δεν στέλνει τίποτα πουθενά.
; ============================================================
Persistent
SetWorkingDir A_ScriptDir
A_HotkeyInterval := 0
ListLines 0
KeyHistory 0
SendMode "Input"
CoordMode "Caret", "Screen"
CoordMode "Mouse", "Screen"

global DATA := A_ScriptDir "\data\", CFG := A_ScriptDir "\settings.ini"
global MYFILE := A_ScriptDir "\my_words.txt", CNTFILE := DATA "counts.txt"
global ElWords := Map(), EnWords := Map(), ElTop := Map(), EnTop := Map()
global ElBuck := Map(), EnBuck := Map(), Phons := Map(), EnFix := Map(), Rules := Map()
global MyWords := Map(), Skip := Map(), Count := Map(), Undone := Map()
global Plain := Map(), KeyPos := Map(), Vowels := "αεηιουω"
global Buf := "", Prev := "", LastTok := "", Dirty := false, LastFix := 0
global CurWin := 0, Blocked := false, IsPwd := false, CheckPwd := true, CurExe := ""
global Enabled := true, DoFix := true, DoSuggest := true, Excluded := Map()
global Items := [], Sel := 1, PopShown := false, Pop := 0, Rows := [], Uia := 0, Seen := 0
global FrWords := Map(), FrTop := Map(), FrBuck := Map(), FrFix := Map(), FrRules := Map(), DoFrench := true
global Ctx := 0      ; >0 γράφεις γαλλικά, <0 αγγλικά

InitTables()
if !LoadData() {
    MsgBox "Δεν βρέθηκε ο φάκελος «data».`n`nΚάνε πρώτα δεξί κλικ στο zip > Εξαγωγή όλων, και μετά άνοιξε το αρχείο από τον φάκελο που θα βγει.", "Write Correct Always", "Icon!"
    ExitApp
}
if (A_Args.Length >= 3 && A_Args[1] = "--test") {
    RunTest(A_Args[2], A_Args[3])
    ExitApp
}
LoadSettings()
if FileExist(A_Startup "\GrafeSosta.lnk") {      ; παλιό όνομα του προγράμματος
    try {
        FileCreateShortcut(A_AhkPath, A_Startup "\WriteCorrectAlways.lnk", A_ScriptDir, '"' A_ScriptFullPath '"')
        FileDelete(A_Startup "\GrafeSosta.lnk")
    }
}
BuildPopup()
BuildTray()
global IH := InputHook("V L20000 I")
IH.BackspaceIsUndo := false
IH.KeyOpt("{All}", "+N")
IH.OnEnd := (h) => (h.EndReason = "Max") ? StartHook() : 0
IH.OnChar := OnCh
IH.OnKeyDown := OnKey
StartHook()
OnExit(SaveCounts)
SetTimer(SaveCounts, 300000)
Notice("Έτοιμο! Γράψε κανονικά.`nCtrl+Alt+T για on/off")

; ------------------------- πλήκτρα --------------------------
^!t::Toggle()
~*LButton::
~*RButton::
~*MButton:: {
    global CheckPwd
    MouseGetPos , , &w
    if (Pop && w = Pop.Hwnd)
        return
    ResetTok(false)
    CheckPwd := true
}
#HotIf PopShown
Tab::Accept(Sel)
Down::MoveSel(1)
Esc::HidePop()
#HotIf PopShown && Sel > 1
Up::MoveSel(-1)
#HotIf EnterNeedsFix()
$Enter::FixThenEnter("{Enter}")
$+Enter::FixThenEnter("+{Enter}")
#HotIf

EnterNeedsFix() {
    return Enabled && DoFix && !Blocked && !IsPwd && !Dirty && Buf != "" && WinExist("A") = CurWin && FixToken(Buf, Prev) != ""
}
FixThenEnter(k) {
    Critical
    n := FixToken(Buf, Prev)
    if (n = "" || !Replace(Buf, n, k))
        SendInput k
    ResetTok(false)
}

StartHook() {
    global Seen := 0
    IH.Start()
}
; Ό,τι γράφτηκε ήδη μετά το σημείο που επεξεργαζόμαστε (γρήγορη πληκτρολόγηση)
Pending() => SubStr(IH.Input, Seen + 1)

; --------------------- παρακολούθηση κειμένου ----------------
OnCh(ih, ch) {
    global Buf, Prev, LastTok, Dirty, LastFix, CheckPwd, Seen
    Critical
    Seen += 1
    if !WinOk()
        return
    if (ch = "`n" || ch = "`r" || ch = "`t") {
        ResetTok(false)
        CheckPwd := true
        return
    }
    if (Ord(ch) < 32)
        return
    if (ch = " ") {
        HidePop()
        LastFix := 0
        if Dirty {
            Dirty := false, Buf := "", Prev := "", LastTok := ""
            return
        }
        if (Buf = "") {
            LastTok := ""
            return
        }
        tok := Buf, Buf := ""
        n := DoFix ? FixToken(tok, Prev) : ""
        if (n != "" && !Replace(tok " ", n " "))
            n := ""
        if (n != "") {
            LastFix := {orig: tok, fixed: n}
        }
        final := n != "" ? n : tok
        TrackLang(final)
        Learn(final)
        LastTok := final
        Prev := RegExMatch(final, "[.!;?]$") ? "" : StrLower(Core(final))
        if (Seen > 15000 && Pending() = "")
            IH.Stop(), StartHook()
        return
    }
    LastFix := 0
    if Dirty
        return
    if (CheckPwd && Buf = "")
        TestPassword()
    if IsPwd
        return
    Buf .= ch
    if (StrLen(Buf) > 60) {
        ResetTok(true)
        return
    }
    if DoSuggest
        SetTimer(UpdateSuggest, -90)
}
OnKey(ih, vk, sc) {
    global Buf, LastTok, LastFix, Dirty, Prev
    Critical
    static mods := Map(0x10,1,0x11,1,0x12,1,0xA0,1,0xA1,1,0xA2,1,0xA3,1,0xA4,1,0xA5,1,0x5B,1,0x5C,1,0x14,1)
    if mods.Has(vk)
        return
    if (GetKeyState("Ctrl", "P") || GetKeyState("Alt", "P") || GetKeyState("LWin", "P") || GetKeyState("RWin", "P")) {
        ResetTok(false)
        return
    }
    if (vk = 8) {
        if !WinOk()
            return
        if LastFix {             ; αναίρεση: το κενό έχει ήδη σβηστεί
            f := LastFix, LastFix := 0
            Replace(f.fixed, f.orig)
            c := StrLower(Core(f.orig))
            Skip[c] := 1
            Undone[c] := Undone.Get(c, 0) + 1
            if (Undone[c] = 2)
                AddMyWord(Core(f.orig))
            Buf := f.orig, LastTok := ""
        } else if (Buf != "") {
            Buf := SubStr(Buf, 1, -1)
            if (Buf = "")
                HidePop()
            else if DoSuggest
                SetTimer(UpdateSuggest, -90)
        } else if (LastTok != "") {
            Buf := LastTok, LastTok := ""
        } else
            ResetTok(!Dirty && Prev != "")
        return
    }
    if ((vk >= 0x21 && vk <= 0x28) || vk = 0x2E)
        ResetTok(true)
}
ResetTok(d) {
    global Buf := "", Prev := "", LastTok := "", LastFix := 0, Dirty := d
    HidePop()
}
WinOk() {
    global CurWin, Blocked, CheckPwd, CurExe
    h := WinExist("A")
    if (h != CurWin) {
        ResetTok(false)
        CurWin := h, CheckPwd := true
        try CurExe := StrLower(WinGetProcessName(h))
        catch
            CurExe := ""
        Blocked := Excluded.Has(CurExe)
    }
    return !Blocked
}
; Αλλάζει μόνο ό,τι διαφέρει, για να μην τρεμοπαίζει το κείμενο
Replace(old, new, key := "") {
    p := Pending()
    if RegExMatch(p, "[\x00-\x1F]")         ; πατήθηκε ήδη Enter/Tab/Backspace: δεν πειράζουμε τίποτα
        return false
    if (key = "")
        old .= p, new .= p, p := ""
    else
        old .= p
    i := 0, m := Min(StrLen(old), StrLen(new))
    while (i < m && SubStr(old, i + 1, 1) == SubStr(new, i + 1, 1))
        i++
    b := StrLen(old) - i, t := SubStr(new, i + 1)
    q := (b ? "{BS " b "}" : "") (t != "" ? "{Text}" t : "")
    if (q != "")
        SendInput q
    if (key != "") {
        SendInput key
        if (p != "")
            SendInput "{Text}" p
    }
    return true
}

; ------------------------- διόρθωση --------------------------
Split3(t, &a, &c, &z) {
    if !RegExMatch(t, "^([(\[«`"'“‘]*)(.*?)([)\]»`"”’.,!;:?·…]*)$", &m)
        return false
    a := m[1], c := m[2], z := m[3]
    return c != ""
}
Core(t) => Split3(t, &a, &c, &z) ? c : t
FixToken(t, prv) {
    if !Split3(t, &a, &c, &z)
        return ""
    c := StrReplace(c, "’", "'")
    if RegExMatch(c, "^[Ͱ-Ͽἀ-῿]+$")
        gr := true
    else if RegExMatch(c, "^[A-Za-zÀ-ÖØ-öø-ÿŒœ'\-]+$")
        gr := false
    else
        return ""
    lo := StrLower(c)
    if Skip.Has(lo)
        return ""
    rest := SubStr(c, 2)
    if !(rest == StrLower(rest))            ; ΟΛΑ ΚΕΦΑΛΑΙΑ, iPhone κλπ.
        return ""
    title := !(SubStr(c, 1, 1) == SubStr(lo, 1, 1))
    n := gr ? FixGreek(lo, prv) : FixLatin(lo, title, prv)
    if (n == "")
        return ""
    if title
        n := StrUpper(SubStr(n, 1, 1)) SubStr(n, 2)
    return (n == c) ? "" : a n z
}
Strip(w) {
    r := ""
    if InStr(w, "œ", true)
        w := StrReplace(w, "œ", "oe")
    Loop Parse w
        r .= Plain.Has(A_LoopField) ? Plain[A_LoopField] : A_LoopField
    return r
}
FindEl(k, &fix, &alts) => FindIn(ElWords, k, &fix, &alts)
FindIn(dict, k, &fix, &alts) {
    p := SubStr(k, 1, 2), fix := "", alts := ""
    if !dict.Has(p)
        return false
    b := dict[p]                ; αναφορά στον κάδο των 2 πρώτων γραμμάτων
    i := InStr(b, "`n" k "`t", true)
    if !i
        return false
    s := i + StrLen(k) + 2
    f := StrSplit(SubStr(b, s, InStr(b, "`n", true, s) - s), "`t")
    fix := f[1], alts := f.Length > 1 ? f[2] : ""
    if (StrLen(fix) = 1 && Ord(fix) < 91) {
        n := Ord(fix) - 64
        w := SubStr(k, -1) == "σ" ? SubStr(k, 1, -1) "ς" : k
        fix := SubStr(w, 1, n - 1) AccOf(SubStr(w, n, 1)) SubStr(w, n + 1)
    }
    return true
}
AccOf(c) => SubStr("άέήίόύώ", InStr("αεηιουω", c, true), 1)
FixGreek(w, prv) {
    k := Strip(w)
    if (StrLen(k) < 2)
        return ""
    plainW := SubStr(k, -1) == "σ" ? SubStr(k, 1, -1) "ς" : k
    hasAcc := !(w == plainW) && !(w == k)
    if (!hasAcc && Rules.Has(k))
        for r in Rules[k]
            if InStr(" " r[1] " ", " " prv " ", true) && prv != ""
                return r[2]
    if FindEl(k, &fix, &alts) {
        if (fix = "")
            return ""
        if (hasAcc && InStr("|" alts "|", "|" w "|", true))
            return ""
        if (!ElTop.Has(k) && StrLen(k) > 3) {   ; σπάνια λέξη, ίσως ορθογραφικό (έρχομε > έρχομαι)
            p := Phon(k)
            if (Phons.Has(p) && Phons[p][2] >= 400 && Phons[p][2] - Phons[p][3] >= 50)
                return Phons[p][1]
        }
        return (fix == w) ? "" : fix
    }
    if (StrLen(k) = 3 && Phons.Has(p := Phon(k)) && Phons[p][2] >= 500 && Phons[p][2] - Phons[p][3] >= 50)
        return Phons[p][1]
    if (StrLen(k) < 4 || !RegExMatch(k, "[αεηιουω]") || RegExMatch(k, "(.)\1\1"))
        return ""
    p := Phon(k)
    if Phons.Has(p) {
        e := Phons[p]
        if (e[2] >= 330 && e[2] - e[3] >= 50)
            return e[1]
        if (e[2] >= 400)
            return ""
    }
    return BestEdit(k, ElTop, "αβγδεζηθικλμνξοπρστυφχψω", 330)
}
Phon(k) {
    k := StrReplace(k, "ου", "U"), k := StrReplace(k, "αι", "ε"), k := StrReplace(k, "ει", "ι")
    k := StrReplace(k, "οι", "ι"), k := StrReplace(k, "υι", "ι")
    k := RegExReplace(k, "([αε])υ", "$1V")
    k := StrReplace(k, "η", "ι"), k := StrReplace(k, "υ", "ι"), k := StrReplace(k, "ω", "ο")
    k := StrReplace(k, "γκ", "G"), k := StrReplace(k, "γγ", "G")
    return RegExReplace(k, "(.)\1+", "$1")
}
; ------------------------- γαλλικά ---------------------------
FixLatin(w, title, prv) {
    asc := RegExMatch(w, "^[a-z']+$")
    if !DoFrench
        return asc ? FixEnglish(w, title) : ""
    if !asc                                       ; έχει τόνους ή παύλα
        return (InStr(w, "-") && Ctx <= 0 && !FrFix.Has(w) && !RegExMatch(w, "[^a-z'\-]")) ? "" : FixFrench(w, prv, true)
    if (Ctx > 0) {
        n := FixFrench(w, prv, true)
        if (n != "" || KnownFr(w) || StrLen(w) < 4 || EnTop.Has(w) || KnownEn(w))
            return n
        return FixEnglish(w, title)
    }
    n := FixEnglish(w, title)
    if (n != "" || EnTop.Has(w) || KnownEn(w) || IsGreeklish(w))
        return n
    if (KnownFr(w) || FrFix.Has(w))
        return FixFrench(w, prv, false)
    return (Ctx < 0 || title) ? "" : FixFrench(w, prv, true)
}
FrCore(w) => RegExReplace(w, "^(jusqu|lorsqu|puisqu|quoiqu|qu|[jldcsnmt])'(?=.)", "")
FrZ(w) {
    k := Strip(FrCore(w))
    return FrTop.Has(k) ? FrTop[k][2] : 0
}
KnownFr(w) => FindIn(FrWords, Strip(FrCore(w)), &a, &b)
FixFrench(w, prv, typos) {
    if FrFix.Has(w)
        return FrFix[w]
    if InStr(w, "-") {
        r := ""
        for part in StrSplit(w, "-") {
            n := StrLen(part) < 2 ? "" : FixFrench(part, "", false)
            r .= (A_Index > 1 ? "-" : "") (n = "" ? part : n)
        }
        return (r == w) ? "" : r
    }
    c := FrCore(w), pre := SubStr(w, 1, StrLen(w) - StrLen(c))
    if InStr(c, "'")
        return ""
    k := Strip(c), n := ""
    if (FrRules.Has(c) && prv != "" && InStr(" " FrRules[c][1] " ", " " prv " ", true))
        return pre FrRules[c][2]
    if (StrLen(k) < 2)
        return ""
    if FindIn(FrWords, k, &fix, &alts) {
        if (k == c && RegExMatch(k, "[^e]e$") && !InStr(" cote peine force cause table place charge domicile gauche ", " " k " ")) {
            e := SubStr(k, 1, -1) "é"             ; j'ai mange > j'ai mangé
            if (InStr("|" alts "|", "|" e "|", true) && RegExMatch(prv, "^(?:[jnlmt]'|qu'|on )?(ai|as|a|avons|avez|ont|avais|avait|avaient|suis|sommes|êtes|été)$"))
                return pre e
        }
        if (fix = "" || (!(k == c) && InStr("|" alts "|", "|" c "|", true)))
            return ""
        return (fix == c) ? "" : pre fix
    }
    if (typos && c == w && RegExMatch(k, "^(qu|[jldnsmt])([aeiouyh].{2,})$", &m) && FindIn(FrWords, m[2], &fix, &alts))
        return m[1] "'" (fix = "" ? m[2] : fix)   ; jhabite > j'habite
    if (!typos || StrLen(k) < 4 || !RegExMatch(k, "[aeiouy]") || RegExMatch(k, "(.)\1\1") || IsGreeklish(k))
        return ""
    n := BestEdit(k, FrTop, "abcdefghijklmnopqrstuvwxyz", 380)
    return n = "" ? "" : pre n
}
; Καταλαβαίνει τη γλώσσα από τις τελευταίες λέξεις
TrackLang(t) {
    global Ctx
    w := StrLower(Core(t))
    if (!DoFrench || !RegExMatch(w, "^[a-zà-öø-ÿœ'\-]+$") || w = "a")
        return
    f := FrFix.Has(w) ? 400 : FrZ(w), e := EnTop.Has(w) ? EnTop[w][2] : EnFix.Has(w) ? 400 : 0
    if RegExMatch(w, "[à-öø-ÿœ]")
        f := Max(f, 400), e := 0
    if (Max(e, f) < 300 || Abs(e - f) < 70)
        return
    d := f > e ? 1 : -1
    Ctx := Max(-3, Min(3, Ctx + (Ctx * d < 0 ? 2 : 1) * d))
}
KnownEn(w) {
    p := SubStr(w, 1, 2)
    return EnWords.Has(p) && InStr(EnWords[p], "`n" w "`n", true)
}
FixEnglish(w, title) {
    if EnFix.Has(w)
        return EnFix[w]
    if EnTop.Has(w)                          ; monday > Monday
        return (EnTop[w][1] == w || StrLen(w) < 4 || IsGreeklish(w) || (DoFrench && FrZ(w) > EnTop[w][2])) ? "" : EnTop[w][1]
    if (StrLen(w) < 4 || title || KnownEn(w) || !RegExMatch(w, "[aeiouy]") || RegExMatch(w, "(.)\1\1") || InStr(w, "'"))
        return ""
    if (SubStr(w, -2) = "in" && KnownEn(w "g"))   ; goin, doin
        return ""
    if (IsGreeklish(w) || (DoFrench && FrZ(w) >= (Ctx < 0 ? 550 : 400)))
        return ""
    return BestEdit(w, EnTop, "abcdefghijklmnopqrstuvwxyz", 380)
}
; Greeklish (kalimera, ti kaneis) - δεν τα πειράζουμε
IsGreeklish(w) {
    static two := [["th","θ"],["ch","χ"],["ps","ψ"],["ks","ξ"],["ou","ου"],["mp","μπ"],["nt","ντ"]]
    static one := Map("a","α","b","β","v","β","g","γ","d","δ","e","ε","z","ζ","h","η","i","ι","j","ξ","k","κ","l","λ","m","μ","n","ν","o","ο","p","π","r","ρ","s","σ","t","τ","u","υ","f","φ","w","ω","y","υ","c","κ","q","κ")
    for x in ["χ", "ξ"] {
        s := w
        for t in two
            s := StrReplace(s, t[1], t[2])
        r := ""
        Loop Parse s
            r .= A_LoopField = "x" ? x : one.Has(A_LoopField) ? one[A_LoopField] : A_LoopField
        for v in [r, StrReplace(r, "υ", "ου")] {
            p := Phon(v)
            if (Phons.Has(p) && Phons[p][2] >= 350)
                return true
        }
    }
    return false
}
; Καλύτερη λέξη με ένα λάθος διαφορά. Διορθώνει μόνο όταν είναι σίγουρο.
BestEdit(w, top, abc, minZ) {
    n := StrLen(w), b1 := 0, b2 := 0, best := "", c := StrSplit(w)
    need := n = 4 ? 500 : n = 5 ? 450 : minZ
    try_(cand, pen) {
        if !top.Has(cand)
            return
        e := top[cand]
        if (e[2] < need || e[1] == best)
            return
        s := e[2] - pen
        if (s > b1)
            b2 := b1, b1 := s, best := e[1]
        else if (s > b2)
            b2 := s
    }
    Loop n {
        i := A_Index, L := SubStr(w, 1, i - 1), R := SubStr(w, i + 1), f := i = 1 ? 120 : 0
        try_(L R, (i > 1 && c[i - 1] == c[i] ? 20 : 70) + f)
        if (i < n && !(c[i] == c[i + 1]))
            try_(L c[i + 1] c[i] SubStr(w, i + 2), 20 + f)
        Loop Parse abc {
            x := A_LoopField
            if !(x == c[i])
                try_(L x R, Sub_(c[i], x) + f)
            try_(L x c[i] R, (x == c[i] ? 20 : 60) + f)
        }
    }
    Loop Parse abc
        try_(w A_LoopField, A_LoopField == c[n] ? 20 : 70)
    return (best != "" && b1 - b2 >= 60) ? best : ""
}
Sub_(a, b) {
    if (InStr("aeiouyαεηιουω", a, true) && InStr("aeiouyαεηιουω", b, true))
        return 60
    if (KeyPos.Has(a) && KeyPos.Has(b)) {
        p := KeyPos[a], q := KeyPos[b]
        if (Abs(p[1] - q[1]) <= 1 && Abs(p[2] - q[2]) <= 1)
            return 60
    }
    return 120
}

; ------------------------- προτάσεις -------------------------
GetSuggest(t, prv) {
    out := [], seen := Map()
    if !Split3(t, &a, &c, &z) || z != "" || (StrLen(c) < 2 && !(DoFrench && Ctx > 0 && StrLower(c) == "a"))
        return out
    if (StrLen(c) = 1)
        return [c == "a" ? "à" : "À"]
    gr := RegExMatch(c, "^[Ͱ-Ͽ]+$")
    if (!gr && !RegExMatch(c, "^[A-Za-zÀ-ÖØ-öø-ÿŒœ']+$"))
        return out
    lo := StrLower(c), k := Strip(lo), acc := !gr && !(k == lo)
    fr := !gr && DoFrench && (acc || Ctx > 0)
    pre := ""
    if (fr && !((q := FrCore(lo)) == lo)) {        ; l'eco > l'école
        pre := SubStr(c, 1, StrLen(lo) - StrLen(q)), k := Strip(q)
        if (StrLen(k) < 2)
            return out
    }
    up := !(SubStr(c, 1, 1) == SubStr(lo, 1, 1))
    allUp := StrLen(c) > 1 && c == StrUpper(c)
    seen[lo] := 1
    add(w) {
        l := StrLower(w)
        if (w = "" || seen.Has(l) && !(l == lo && !(w == lo) && !up) || out.Length >= 5)
            return
        seen[l] := 1
        if allUp
            w := StrUpper(gr ? StrReplace(Strip(l), "ς", "σ") : l)
        else if up
            w := StrUpper(SubStr(w, 1, 1)) SubStr(w, 2)
        if !(w == c)
            out.Push(w)
    }
    fx := (!Skip.Has(lo) && !allUp) ? Core(FixToken(t, prv)) : ""
    if (fx != "" && SubStr(Strip(StrLower(fx)), 1, StrLen(pre k)) == StrLower(pre) k)
        add(fx), fx := ""
    if (gr && FindEl(k, &fix, &alts)) {      ; πότε / ποτέ, κάνεις / κανείς
        n := 0
        Loop Parse alts, "|" {
            q := ElTop.Has(k) || StrLen(k) <= 3
            if (q && n < 2 && !RegExMatch(A_LoopField, "[άέήίόύώ].*[άέήίόύώ]"))
                add(A_LoopField), n++
        }
    }
    if (fr && FindIn(FrWords, k, &fix, &alts)) {   ; mange / mangé
        n := 0
        Loop Parse fix "|" alts, "|"
            if (A_LoopField != "" && n < 3 && !(A_LoopField == k))
                add(pre A_LoopField), n++
    }
    mine := ""
    for w, cnt in Count
        if (pre = "" && cnt >= 3 && (gr || !DoFrench || fr = !EnTop.Has(w)) && SubStr(Strip(w), 1, StrLen(k)) == k && StrLen(w) > StrLen(k))
            mine .= Format("{:06}", cnt) "`t" w "`n"
    if (mine != "") {
        n := 0
        Loop Parse Sort(mine, "R"), "`n" {
            if (A_LoopField = "" || n >= 2)
                break
            w := SubStr(A_LoopField, 8), kk := Strip(w)
            tp := gr ? ElTop : fr ? FrTop : EnTop
            add(tp.Has(kk) && StrLower(tp[kk][1]) == w ? tp[kk][1] : w), n++
        }
    }
    for w in MyWords
        if (SubStr(gr ? Strip(w) : w, 1, StrLen(k)) == k)
            add(w)
    p := SubStr(k, 1, 2)
    for src in gr ? [ElBuck] : fr ? [FrBuck] : (DoFrench && Ctx = 0) ? [EnBuck, FrBuck] : [EnBuck] {
        if !src.Has(p)
            continue
        s := src[p], pos := 1
        cap := (A_Index = 1 && !gr && !fr && DoFrench && Ctx = 0) ? 3 : 5   ; άγνωστη γλώσσα: 3 αγγλικές, 2 γαλλικές
        while (out.Length < cap && (i := InStr(s, "`n" k, true, pos))) {
            j := InStr(s, "`t", true, i), e := InStr(s, "`n", true, j)
            add(pre SubStr(s, j + 1, e - j - 1)), pos := e
        }
    }
    if (fr && !out.Length && EnBuck.Has(p)) {
        s := EnBuck[p], pos := 1
        while (out.Length < 3 && (i := InStr(s, "`n" k, true, pos))) {
            j := InStr(s, "`t", true, i), e := InStr(s, "`n", true, j)
            add(SubStr(s, j + 1, e - j - 1)), pos := e
        }
    }
    if (fx != "") {                          ; διόρθωση που αλλάζει γράμματα
        if (out.Length = 5)
            out.Pop()
        add(fx)
    }
    return out
}
UpdateSuggest() {
    global Items, Sel
    if (!Enabled || Buf = "" || Pending() != "" || Dirty || IsPwd || Blocked || !DoSuggest)
        return HidePop()
    Items := GetSuggest(Buf, Prev), Sel := 1
    if !Items.Length
        return HidePop()
    ShowPop()
}
Accept(i) {
    global Buf
    Critical
    if (i > Items.Length || Buf = "")
        return HidePop()
    Split3(Buf, &a, &c, &z)
    n := a Items[i]
    if !Replace(Buf, n)
        return HidePop()
    Buf := n
    SetTimer(UpdateSuggest, 0)
    HidePop()
}
MoveSel(d) {
    global Sel := Max(1, Min(Items.Length, Sel + d))
    Paint()
}
BuildPopup() {
    global Pop, Rows
    Pop := Gui("+AlwaysOnTop -Caption +ToolWindow +Border +E0x08000000 -DPIScale")
    Pop.BackColor := "202124", Pop.MarginX := 0, Pop.MarginY := 0
    s := A_ScreenDPI / 96
    Pop.SetFont("s11 cE8EAED", "Segoe UI")
    Loop 5 {
        t := Pop.AddText("x0 y" Round((A_Index - 1) * 28 * s) " w" Round(240 * s) " h" Round(28 * s) " +0x200 Background202124", "")
        t.OnEvent("Click", ((i, *) => Accept(i)).Bind(A_Index))
        Rows.Push(t)
    }
}
Paint() {
    for i, r in Rows {
        r.Opt("Background" (i = Sel ? "3C5A99" : "202124"))
        r.Value := i <= Items.Length ? "   " Items[i] (i = Sel ? "    [Tab]" : "") : ""
        r.Redraw()
    }
}
ShowPop() {
    global PopShown
    s := A_ScreenDPI / 96, w := Round(240 * s), h := Round(28 * s) * Items.Length
    Paint()
    if CaretPos(&x, &y, &ch) {
        y2 := y + ch + 6
    } else {                                 ; άγνωστη θέση: κάτω μέρος παραθύρου
        try WinGetPos(&wx, &wy, &ww, &wh, "A")
        catch
            return
        x := wx + (ww - w) // 2, y := wy + wh - h - Round(130 * s), y2 := y
    }
    Loop MonitorGetCount() {
        MonitorGetWorkArea(A_Index, &ml, &mt, &mr, &mb)
        if (x >= ml && x < mr && y >= mt && y < mb) {
            x := Min(x, mr - w)
            if (y2 + h > mb)
                y2 := y - h - 6
            break
        }
    }
    Pop.Show("NA x" x " y" y2 " w" w " h" h)
    PopShown := true
}
HidePop() {
    global PopShown
    SetTimer(UpdateSuggest, 0)
    if PopShown {
        PopShown := false
        Pop.Hide()
    }
}
CaretPos(&x, &y, &h) {
    h := 20
    try {
        if CaretGetPos(&x, &y) && (x || y)
            return true
    }
    try {                                    ; Chrome, Edge, Electron
        static iid := GuidBuf("{618736E0-3C3D-11CF-810C-00AA00389B71}")
        hw := WinExist("A")
        try hw := ControlGetFocus("A") || hw
        if !DllCall("oleacc\AccessibleObjectFromWindow", "ptr", hw, "uint", 0xFFFFFFF8, "ptr", iid, "ptr*", &pa := 0) && pa {
            acc := ComValue(9, pa, 1)
            b := Buffer(16, 0)
            acc.accLocation(ComValue(0x4003, b.Ptr), ComValue(0x4003, b.Ptr + 4), ComValue(0x4003, b.Ptr + 8), ComValue(0x4003, b.Ptr + 12), 0)
            x := NumGet(b, 0, "int"), y := NumGet(b, 4, "int"), h := NumGet(b, 12, "int")
            if (x || y)
                return true
        }
    }
    return false
}
GuidBuf(s) {
    b := Buffer(16)
    DllCall("ole32\CLSIDFromString", "wstr", s, "ptr", b)
    return b
}

; -------------------- πεδία κωδικών πρόσβασης ----------------
TestPassword() {
    global IsPwd := false, CheckPwd := false, Uia
    try {
        if (h := ControlGetFocus("A")) && InStr(WinGetClass(h), "Edit") && (ControlGetStyle(h) & 0x20) {
            IsPwd := true
            return
        }
    }
    try {
        if !Uia
            Uia := ComObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", "{30cbe57d-d9d0-452a-ab13-7ac5ac4825ee}")
        el := 0, v := Buffer(24, 0)
        ComCall(8, Uia, "ptr*", &el)                     ; GetFocusedElement
        if el {
            ComCall(10, el, "int", 30019, "ptr", v)      ; IsPassword
            IsPwd := NumGet(v, 0, "ushort") = 11 && NumGet(v, 8, "short") != 0
            ObjRelease(el)
        }
    }
}

; ------------------------ μάθηση λέξεων ----------------------
; Μετράει μόνο λέξεις που υπάρχουν ήδη στα λεξικά, ποτέ άγνωστο κείμενο.
Learn(t) {
    w := StrLower(Core(t))
    if (StrLen(w) < 4)
        return
    if RegExMatch(w, "^[Ͱ-Ͽ]+$") {
        k := Strip(w)
        if !ElTop.Has(k) || !(StrLower(ElTop[k][1]) == w)
            return
    } else {
        k := Strip(w)
        if !(EnTop.Has(w) || DoFrench && FrTop.Has(k) && StrLower(FrTop[k][1]) == w)
            return
    }
    Count[w] := Count.Get(w, 0) + 1
}
SaveCounts(*) {
    s := ""
    for w, n in Count
        s .= w "`t" n "`n"
    try {
        f := FileOpen(CNTFILE, "w", "UTF-8")
        f.Write(s), f.Close()
    }
}
AddMyWord(w) {
    l := StrLower(w)
    if MyWords.Has(l)
        return
    MyWords[l] := 1, Skip[l] := 1
    try FileAppend(l "`n", MYFILE, "UTF-8")
    Notice("Έμαθα τη λέξη «" l "»")
}

; ------------------------- φόρτωση ---------------------------
InitTables() {
    for a, b in Map("ά","α","έ","ε","ή","η","ί","ι","ό","ο","ύ","υ","ώ","ω","ϊ","ι","ϋ","υ","ΐ","ι","ΰ","υ","ς","σ","à","a","â","a","ä","a","ç","c","é","e","è","e","ê","e","ë","e","î","i","ï","i","ô","o","ö","o","ù","u","û","u","ÿ","y","æ","ae")
        Plain[a] := b
    for rows in [["qwertyuiop","asdfghjkl","zxcvbnm"], ["·ςερτυθιοπ","ασδφγηξκλ","ζχψωβνμ"]]
        for r, s in rows
            Loop Parse s
                KeyPos[A_LoopField] := [r, A_Index + (r - 1) * 0.5]
}
Buckets(file, m) {
    s := FileRead(file, "UTF-8"), i := InStr(s, "#")
    while i {
        j := InStr(s, "`n#", true, i)
        e := InStr(s, "`n", true, i)
        m[SubStr(s, i + 1, e - i - 1)] := j ? SubStr(s, e, j - e + 1) : SubStr(s, e)
        i := j ? j + 1 : 0
    }
}
LoadData() {
    for f in ["el_words.txt", "en_words.txt", "el_top.txt", "en_top.txt", "en_fix.txt", "rules.txt", "fr_words.txt", "fr_top.txt", "fr_fix.txt", "fr_rules.txt"]
        if !FileExist(DATA f)
            return false
    Buckets(DATA "el_words.txt", ElWords)
    Buckets(DATA "en_words.txt", EnWords)
    Loop Parse FileRead(DATA "el_top.txt", "UTF-8"), "`n" {
        if (A_LoopField = "")
            continue
        f := StrSplit(A_LoopField, "`t"), z := Integer(f[3])
        if !ElTop.Has(f[1])
            ElTop[f[1]] := [f[2], z]
        if !Phons.Has(f[4])
            Phons[f[4]] := [f[2], z, 0, f[1]]
        else if (Phons[f[4]][3] = 0 && !(Phons[f[4]][4] == f[1]))
            Phons[f[4]][3] := z
        AddB(ElBuck, f[1], f[2])
    }
    Loop Parse FileRead(DATA "en_top.txt", "UTF-8"), "`n" {
        if (A_LoopField = "")
            continue
        f := StrSplit(A_LoopField, "`t")
        EnTop[f[1]] := [f[2], Integer(f[3])]
        AddB(EnBuck, f[1], f[2])
    }
    Loop Parse FileRead(DATA "en_fix.txt", "UTF-8"), "`n", "`r"
        if InStr(A_LoopField, "`t")
            f := StrSplit(A_LoopField, "`t"), EnFix[f[1]] := f[2]
    Loop Parse FileRead(DATA "rules.txt", "UTF-8"), "`n", "`r"
        if InStr(A_LoopField, "`t") {
            f := StrSplit(A_LoopField, "`t")
            if !Rules.Has(f[1])
                Rules[f[1]] := []
            Rules[f[1]].Push([f[2], f[3]])
        }
    Buckets(DATA "fr_words.txt", FrWords)
    Loop Parse FileRead(DATA "fr_top.txt", "UTF-8"), "`n" {
        if (A_LoopField = "")
            continue
        f := StrSplit(A_LoopField, "`t")
        if !FrTop.Has(f[1])
            FrTop[f[1]] := [f[2], Integer(f[3])]
        AddB(FrBuck, f[1], f[2])
    }
    Loop Parse FileRead(DATA "fr_fix.txt", "UTF-8"), "`n", "`r"
        if InStr(A_LoopField, "`t")
            f := StrSplit(A_LoopField, "`t"), FrFix[f[1]] := f[2]
    Loop Parse FileRead(DATA "fr_rules.txt", "UTF-8"), "`n", "`r"
        if InStr(A_LoopField, "`t")
            f := StrSplit(A_LoopField, "`t"), FrRules[f[1]] := [f[2], f[3]]
    if FileExist(MYFILE)
        Loop Parse FileRead(MYFILE, "UTF-8"), "`n", "`r"
            if ((w := StrLower(Trim(A_LoopField))) != "" && SubStr(w, 1, 1) != "#")
                MyWords[w] := 1, Skip[w] := 1
    if FileExist(CNTFILE)
        Loop Parse FileRead(CNTFILE, "UTF-8"), "`n", "`r"
            if InStr(A_LoopField, "`t")
                f := StrSplit(A_LoopField, "`t"), Count[f[1]] := Integer(f[2])
    return true
}
AddB(m, k, w) {
    if (StrLen(k) < 2)
        return
    p := SubStr(k, 1, 2)
    m[p] := (m.Has(p) ? m[p] : "`n") k "`t" w "`n"
}
LoadSettings() {
    global DoFix, DoSuggest, DoFrench
    DoFrench := IniRead(CFG, "main", "french", 1) = 1
    def := "code.exe,cursor.exe,devenv.exe,windowsterminal.exe,cmd.exe,powershell.exe,pwsh.exe,conhost.exe,putty.exe,mstsc.exe,keepass.exe,keepassxc.exe,1password.exe,bitwarden.exe"
    DoFix := IniRead(CFG, "main", "fix", 1) = 1
    DoSuggest := IniRead(CFG, "main", "suggest", 1) = 1
    Loop Parse IniRead(CFG, "main", "excluded", def), ","
        if (A_LoopField != "")
            Excluded[StrLower(Trim(A_LoopField))] := 1
}
SaveSettings() {
    s := ""
    for e in Excluded
        s .= (s = "" ? "" : ",") e
    IniWrite(DoFix ? 1 : 0, CFG, "main", "fix")
    IniWrite(DoSuggest ? 1 : 0, CFG, "main", "suggest")
    IniWrite(DoFrench ? 1 : 0, CFG, "main", "french")
    IniWrite(s, CFG, "main", "excluded")
}

; --------------------------- μενού ---------------------------
BuildTray() {
    global T1 := "Ενεργό (Ctrl+Alt+T)", T2 := "Αυτόματη διόρθωση και τόνοι", T3 := "Προτάσεις λέξεων", T4 := "Άνοιγμα μαζί με τα Windows", T5 := "Να δουλεύει και στο VS Code", T6 := "Γαλλικά"
    m := A_TrayMenu
    m.Delete()
    m.Add(T1, (*) => Toggle())
    m.Add(T2, (*) => Flip("DoFix"))
    m.Add(T3, (*) => Flip("DoSuggest"))
    m.Add(T6, (*) => Flip("DoFrench"))
    m.Add()
    m.Add(T5, (*) => FlipApp("code.exe"))
    m.Add("On/off στο τελευταίο πρόγραμμα που έγραψες", (*) => FlipApp(CurExe))
    m.Add("Οι λέξεις μου", EditWords)
    m.Add(T4, FlipStartup)
    m.Add()
    m.Add("Έξοδος", (*) => ExitApp())
    m.Default := T1
    RefreshTray()
}
RefreshTray() {
    m := A_TrayMenu
    for p in [[T1, Enabled], [T2, DoFix], [T3, DoSuggest], [T6, DoFrench], [T4, FileExist(A_Startup "\WriteCorrectAlways.lnk") != ""], [T5, !Excluded.Has("code.exe")]]
        p[2] ? m.Check(p[1]) : m.Uncheck(p[1])
    A_IconTip := "Write Correct Always: " (Enabled ? "ενεργό" : "κλειστό")
    try TraySetIcon(Enabled ? A_AhkPath : "shell32.dll", Enabled ? 1 : 110)
}
Toggle() {
    global Enabled := !Enabled
    ResetTok(false)
    Enabled ? StartHook() : IH.Stop()
    RefreshTray()
    Notice(Enabled ? "Διόρθωση: ΑΝΟΙΧΤΗ" : "Διόρθωση: ΚΛΕΙΣΤΗ")
}
Flip(n) {
    global DoFix, DoSuggest, DoFrench, Ctx
    if (n = "DoFix")
        DoFix := !DoFix
    else if (n = "DoFrench")
        DoFrench := !DoFrench, Ctx := 0
    else
        DoSuggest := !DoSuggest
    HidePop(), SaveSettings(), RefreshTray()
}
FlipApp(e) {
    global CurWin := 0
    if (e = "" || e = "explorer.exe")
        return Notice("Γράψε πρώτα κάτι στο πρόγραμμα και ξαναδοκίμασε.")
    if Excluded.Has(e)
        Excluded.Delete(e)
    else
        Excluded[e] := 1
    SaveSettings(), RefreshTray()
    Notice(e ": " (Excluded.Has(e) ? "ΚΛΕΙΣΤΟ" : "ΑΝΟΙΧΤΟ"))
}
FlipStartup(*) {
    l := A_Startup "\WriteCorrectAlways.lnk"
    if FileExist(l)
        FileDelete(l)
    else
        FileCreateShortcut(A_AhkPath, l, A_ScriptDir, '"' A_ScriptFullPath '"')
    RefreshTray()
}
EditWords(*) {
    if !FileExist(MYFILE)
        FileAppend("# Μία λέξη σε κάθε γραμμή. Δεν θα διορθώνονται ποτέ. Μετά την αλλαγή, άνοιξε ξανά το πρόγραμμα.`n", MYFILE, "UTF-8")
    Run('notepad.exe "' MYFILE '"')
}
Notice(s) {
    ToolTip(s, A_ScreenWidth - 320, A_ScreenHeight - 140)
    SetTimer(() => ToolTip(), -2500)
}

; --------------------------- έλεγχος -------------------------
RunTest(inp, outp) {
    o := "", t0 := A_TickCount, n := 0, mx := 0
    Loop Parse FileRead(inp, "UTF-8"), "`n", "`r" {
        if (A_LoopField = "")
            continue
        f := StrSplit(A_LoopField, "`t")
        DllCall("QueryPerformanceCounter", "int64*", &q1 := 0)
        if (f[1] = "s") {                    ; ολόκληρη πρόταση
            global Ctx := 0
            r := "", pv := ""
            for t in StrSplit(f[3], " ") {
                nn := FixToken(t, pv), t := nn = "" ? t : nn
                TrackLang(t), r .= t " ", pv := StrLower(Core(t))
            }
        } else if (f[1] = "?") {
            r := ""
            for w in GetSuggest(f[3], f[2])
                r .= w " "
        } else
            r := FixToken(f[3], f[2])
        DllCall("QueryPerformanceCounter", "int64*", &q2 := 0), DllCall("QueryPerformanceFrequency", "int64*", &fq := 0)
        ms := (q2 - q1) * 1000 / fq, mx := Max(mx, ms), n++
        o .= f[3] "`t" r "`n"
    }
    f := FileOpen(outp, "w", "UTF-8-RAW")
    f.Write(o "#avg " Round((A_TickCount - t0) / Max(n, 1), 2) "ms max " Round(mx, 1) "ms"), f.Close()
}
