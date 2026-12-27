#!/bin/bash
# Write Correct Always - εγκατάσταση για Linux
set -e
cd "$(dirname "$0")"
if ! /usr/bin/python3 -c "import tkinter, Xlib" 2>/dev/null; then
  echo "Εγκαθιστώ όσα χρειάζονται (θα ζητηθεί ο κωδικός σου)..."
  if command -v apt-get >/dev/null; then sudo apt-get install -y python3-tk python3-xlib libxkbcommon0
  elif command -v dnf >/dev/null; then sudo dnf install -y python3-tkinter python3-xlib libxkbcommon
  elif command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm tk python-xlib libxkbcommon
  elif command -v zypper >/dev/null; then sudo zypper install -y python3-tk python3-python-xlib libxkbcommon0
  else echo "Βάλε με το χέρι: tkinter, python-xlib, libxkbcommon"; exit 1; fi
fi
[ -d data ] || /usr/bin/python3 -m zipfile -e ../data.zip .
D="$HOME/.local/share/write-correct-always"
pkill -f "$D/linux.py" 2>/dev/null || true
mkdir -p "$D" "$HOME/.config/autostart"
cp -r ./*.py data "$D/"
cat > "$HOME/.config/autostart/write-correct-always.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Write Correct Always
Exec=/usr/bin/python3 "$D/linux.py"
EOF
if [ "$XDG_SESSION_TYPE" = wayland ]; then
  echo "ΠΡΟΣΟΧΗ: τρέχεις Wayland. Θα δουλεύει μόνο σε εφαρμογές X11."
  echo "Αν υπάρχει, διάλεξε σύνδεση «Xorg / X11» από το γρανάζι στην οθόνη εισόδου."
fi
sleep 1
nohup /usr/bin/python3 "$D/linux.py" >"$D/log.txt" 2>&1 &
echo "Έτοιμο! Τρέχει τώρα και θα ανοίγει μόνο του σε κάθε σύνδεση."
