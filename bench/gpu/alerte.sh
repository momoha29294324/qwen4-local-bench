#!/bin/bash
# Alerte forte de fin : volume au max, notification, sons + voix, puis volume remis comme avant.
MSG="${1:-Fini}"
V=$(osascript -e 'output volume of (get volume settings)' 2>/dev/null); M=$(osascript -e 'output muted of (get volume settings)' 2>/dev/null)
osascript -e 'set volume without output muted' -e 'set volume output volume 100' 2>/dev/null
osascript -e "display notification \"$MSG\" with title \"Bench Qwen4\"" 2>/dev/null
for i in 1 2 3; do afplay /System/Library/Sounds/Glass.aiff; afplay /System/Library/Sounds/Hero.aiff; done
say -v Thomas "$MSG" 2>/dev/null || say "$MSG"
for i in 1 2; do afplay /System/Library/Sounds/Sosumi.aiff; done
osascript -e "set volume output volume ${V:-50}" 2>/dev/null; [ "$M" = true ] && osascript -e 'set volume with output muted' 2>/dev/null
