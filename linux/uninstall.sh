#!/bin/bash
D="$HOME/.local/share/write-correct-always"
pkill -f "$D/linux.py"
rm -f "$HOME/.config/autostart/write-correct-always.desktop" "$D"/*.py "$D"/log.txt
rm -rf "$D/data" "$D/licenses" "$D/__pycache__"
rmdir "$D" 2>/dev/null
echo "Αφαιρέθηκε. Οι λέξεις σου έμειναν στο ~/.config/write-correct-always"
