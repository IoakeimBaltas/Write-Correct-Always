# Write-Correct-Always (WCA)

**A T9 alternative for PC**: phone-style word prediction and autocorrect for your normal computer keyboard.

Free and offline, for **Greek, English and French**. It adds missing accents, fixes typos and suggests words as you type, in most apps.

| You type | You get |
|---|---|
| `σιμερα εχω δουλια` | σήμερα έχω δουλειά |
| `i dont know teh answer` | I don't know the answer |
| `je suis tres content` | je suis très content |

It works like the predictive text on a phone, but you type on your full keyboard, not on a number pad. The menus are in Greek.

## Features

- Adds Greek and French accents when you press Space
- Fixes common typos and phonetic Greek misspellings (`τιλεφωνο` → `τηλέφωνο`)
- Suggests up to five words while you type
- Works out whether you are writing English or French, with no French keyboard needed
- Leaves Greeklish, web addresses, emails and ALL CAPS alone
- Undoes a correction with one Backspace, and learns the word if you undo it twice
- Runs offline: nothing you type is sent anywhere

## Download

| System | File | Status |
|---|---|---|
| Windows 10/11 | [WriteCorrectAlways.zip](https://github.com/IoakeimBaltas/Write-Correct-Always/releases/latest/download/WriteCorrectAlways.zip) | Main version |
| Linux (X11) | [WriteCorrectAlways_Linux.zip](https://github.com/IoakeimBaltas/Write-Correct-Always/releases/latest/download/WriteCorrectAlways_Linux.zip) | Early version |
| macOS | [WriteCorrectAlways_Mac.zip](https://github.com/IoakeimBaltas/Write-Correct-Always/releases/latest/download/WriteCorrectAlways_Mac.zip) | Experimental, not yet tested on a real Mac |

## Install

### Windows

1. Extract the whole zip to a permanent folder.
2. Open `WriteCorrectAlways.exe`. A green **H** appears next to the clock.
3. To start it with Windows, right-click the **H** and choose **Άνοιγμα μαζί με τα Windows**.

Turn off Windows' own autocorrect and text suggestions, so that the two don't both correct you.

To run it from source, install [AutoHotkey v2](https://www.autohotkey.com/) extract `data.zip` into the `windows` folder, and open `windows/WriteCorrectAlways.ahk`.

### Linux

```bash
bash install.sh
```

It needs an X11 session. On Wayland it only works in some apps. Check yours with `echo $XDG_SESSION_TYPE`.

### macOS

```bash
bash install.command
```

Then allow **Python** in System Settings > Privacy & Security > Accessibility.

## Shortcuts

| Key | Action |
|---|---|
| Space | Correct the word |
| Enter | Correct the word (Windows and macOS) |
| Backspace, right after a correction | Undo it |
| Tab | Insert the selected suggestion |
| ↓ / ↑ | Choose another suggestion |
| Esc | Hide suggestions |
| Ctrl+Alt+T (Windows), Ctrl+Alt+G (Linux), Ctrl+Option+T (macOS) | Turn on or off |

## Privacy

To correct words, the app has to read what you type. It does this only on your computer and has no network code. The macOS installer does download its Python libraries.

It saves two things locally: how often you use words that are already in its dictionaries, and the words you teach it.

On Windows it tries to detect password fields and ignore them. On Linux it can't detect them, so turn it off before typing a password that contains spaces.

## Known limits

- Words whose meaning depends on the accent, such as `ποτέ / πότε` or `ou / où`, are not always corrected.
- It may change names or slang it doesn't know.
- It is off by default in VS Code, terminals and password managers.
- Some games and remote desktop apps may not work with it.

## Project layout

- `windows/`: AutoHotkey v2 version
- `linux/`, `mac/`: Python versions, sharing the same `engine.py`
- `data.zip`: the word lists, shared by all versions. The Linux and macOS installers extract it for you
- `licenses/`: third-party licences

## Trademark note

T9 is a trademark of its owner. This project is independent and not affiliated with it.

## Credits and licences

The code in this repository is under the [MIT License](LICENSE). The word lists are derived from the sources below and keep their own licences:

- Greek: el_GR dictionary by Steve Stavropoulos and contributors (MPL 1.1 / GPL 2.0 / LGPL 2.1)
- French: Dictionnaires orthographiques français by Olivier R. and contributors (MPL 2.0)
- English: Hunspell dictionaries derived from SCOWL (see `licenses/`)
- Word frequencies: [wordfreq](https://github.com/rspeer/wordfreq) by Robyn Speer (data CC BY-SA 4.0)

`WriteCorrectAlways.exe` in the Windows download is an unmodified, renamed copy of [AutoHotkey v2.0.19](https://github.com/AutoHotkey/AutoHotkey/tree/v2.0.19) (GPL v2).

---

## Ελληνικά

**Εναλλακτική του T9 για υπολογιστή:** προβλέπει και διορθώνει λέξεις όπως στο κινητό, με το κανονικό σου πληκτρολόγιο.

Δωρεάν αυτόματη διόρθωση για **ελληνικά, αγγλικά και γαλλικά**, χωρίς ίντερνετ. Βάζει τόνους, διορθώνει λάθη και προτείνει λέξεις ενώ γράφεις.

**Windows:** κατέβασε το `WriteCorrectAlways.zip`, κάνε εξαγωγή όλων και άνοιξε το `WriteCorrectAlways.exe`. Με **Ctrl+Alt+T** το ανοίγεις ή το κλείνεις, και με **Backspace** αμέσως μετά αναιρείς μια διόρθωση.

Οδηγίες για κάθε σύστημα υπάρχουν στο `README.txt` του κάθε φακέλου.
