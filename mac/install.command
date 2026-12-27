#!/bin/bash
# Write Correct Always - εγκατάσταση για macOS
set -e
cd "$(dirname "$0")"
if ! xcode-select -p >/dev/null 2>&1 && ! command -v /usr/local/bin/python3 /opt/homebrew/bin/python3 >/dev/null; then
  xcode-select --install || true
  echo "Άνοιξε παράθυρο εγκατάστασης εργαλείων της Apple. Όταν τελειώσει, τρέξε ξανά αυτή την εντολή."
  exit 1
fi
[ -d data ] || python3 -m zipfile -e ../data.zip .
D="$HOME/Library/Application Support/WriteCorrectAlways"
P="$HOME/Library/LaunchAgents/io.github.ioakeimbaltas.writecorrectalways.plist"
launchctl unload "$P" 2>/dev/null || true
mkdir -p "$D/app" "$HOME/Library/LaunchAgents"
cp -R ./*.py data "$D/app/"
python3 -m venv "$D/venv"
"$D/venv/bin/python" -m pip install -q --upgrade pip
"$D/venv/bin/python" -m pip install -q pyobjc-framework-Cocoa pyobjc-framework-Quartz pyobjc-framework-ApplicationServices
cat > "$P" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>io.github.ioakeimbaltas.writecorrectalways</string>
<key>ProgramArguments</key><array><string>$D/venv/bin/python</string><string>$D/app/mac.py</string></array>
<key>RunAtLoad</key><true/>
<key>LimitLoadToSessionType</key><string>Aqua</string>
<key>StandardErrorPath</key><string>$D/log.txt</string>
</dict></plist>
EOF
launchctl load "$P"
echo "Έτοιμο! Δώσε την άδεια: Ρυθμίσεις συστήματος > Απόρρητο και ασφάλεια > Προσβασιμότητα > Python"
