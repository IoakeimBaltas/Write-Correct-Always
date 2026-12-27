#!/bin/bash
D="$HOME/Library/Application Support/WriteCorrectAlways"
P="$HOME/Library/LaunchAgents/io.github.ioakeimbaltas.writecorrectalways.plist"
launchctl unload "$P" 2>/dev/null
rm -f "$P"
rm -rf "$D/app" "$D/venv"
echo "Αφαιρέθηκε. Οι λέξεις σου έμειναν στο $D"
