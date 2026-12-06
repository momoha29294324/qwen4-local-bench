#!/bin/bash
# Usage : grade.sh DOSSIER_DU_PROJET  -> "SCORE x/N" puis le détail
D="$1"; H="$(cd "$(dirname "$0")" && pwd)"
TMP=$(mktemp -d); cp -cR "$D/." "$TMP/" 2>/dev/null || cp -R "$D/." "$TMP/"
cp "$H/test_hidden.py" "$TMP/test_hidden_grader.py"
cd "$TMP" && OUT=$(perl -e 'alarm 300; exec @ARGV' /opt/homebrew/bin/python3 -m unittest -v test_hidden_grader 2>&1)
OK=$(echo "$OUT" | grep -cE '\.\.\. ok$')
echo "SCORE $OK/36"
echo "$OUT" | grep -E '\.\.\. (ok|FAIL|ERROR)$'
echo "$OUT" | grep -E '^(Ran|FAILED|OK|ImportError|ModuleNotFoundError|SyntaxError)' | head -5
rm -rf "$TMP"
