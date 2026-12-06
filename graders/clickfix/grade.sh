#!/bin/bash
# Usage : grade.sh DOSSIER -> "SCORE x/25" (11 tests des 5 bugs + 14 tests de non-régression), puis le détail
D="$1"; H="$(cd "$(dirname "$0")" && pwd)"
TMP=$(mktemp -d); cp -R "$D/src" "$TMP/src"
cp "$H/test_hidden.py" "$TMP/test_hidden_grader.py"
cd "$TMP" && OUT=$(perl -e 'alarm 120; exec @ARGV' /opt/homebrew/bin/python3 -m unittest -v test_hidden_grader 2>&1)
OK=$(echo "$OUT" | grep -cE '\.\.\. ok$')
ISS=$(echo "$OUT" | grep -E '^test_i[0-9]' | grep -cE '\.\.\. ok$')
REG=$(echo "$OUT" | grep -E '^test_r_' | grep -cE '\.\.\. ok$')
echo "SCORE $OK/25 (bugs $ISS/11, non-régression $REG/14)"
echo "$OUT" | grep -E '\.\.\. (ok|FAIL|ERROR)$'
echo "$OUT" | grep -E '^(Ran|FAILED|OK|ImportError|ModuleNotFoundError|SyntaxError)' | head -5
rm -rf "$TMP"
