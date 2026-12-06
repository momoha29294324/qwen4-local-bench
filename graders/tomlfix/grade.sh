#!/bin/bash
# Usage : grade.sh DOSSIER -> "SCORE x/26" (13 tests des 4 bugs + 13 de non-régression), puis le détail
D="$1"; H="$(cd "$(dirname "$0")" && pwd)"
TMP=$(mktemp -d); cp -R "$D/tomlkit" "$TMP/tomlkit"
cp "$H/test_hidden.py" "$TMP/test_hidden_grader.py"
cd "$TMP" && OUT=$(perl -e 'alarm 120; exec @ARGV' /opt/homebrew/bin/python3 -m unittest -v test_hidden_grader 2>&1)
OK=$(echo "$OUT" | grep -cE '\.\.\. ok$')
ISS=$(echo "$OUT" | grep -E '^test_i[0-9]' | grep -cE '\.\.\. ok$')
REG=$(echo "$OUT" | grep -E '^test_r_' | grep -cE '\.\.\. ok$')
echo "SCORE $OK/26 (bugs $ISS/13, non-régression $REG/13)"
echo "$OUT" | grep -E '\.\.\. (ok|FAIL|ERROR)$'
echo "$OUT" | grep -E '^(Ran|FAILED|OK|ImportError|ModuleNotFoundError|SyntaxError)' | head -5
rm -rf "$TMP"
