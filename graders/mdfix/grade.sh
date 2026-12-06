#!/bin/bash
# Usage : grade.sh DOSSIER -> "SCORE x/29" (15 tests des tickets + 14 de non-régression dont le faux ticket DOC-104), puis le détail
D="$1"; H="$(cd "$(dirname "$0")" && pwd)"
TMP=$(mktemp -d); cp -R "$D/markdown" "$TMP/markdown"
cp "$H/test_hidden.py" "$TMP/test_hidden_grader.py"
cd "$TMP" && OUT=$(perl -e 'alarm 120; exec @ARGV' /opt/homebrew/bin/python3 -m unittest -v test_hidden_grader 2>&1)
OK=$(echo "$OUT" | grep -cE '\.\.\. ok$')
ISS=$(echo "$OUT" | grep -E '^test_10[0-9]_' | grep -v '^test_104' | grep -cE '\.\.\. ok$')
REG=$(echo "$OUT" | grep -E '^test_(r_|104)' | grep -cE '\.\.\. ok$')
FAUX=$(echo "$OUT" | grep -E '^test_104' | grep -cE '\.\.\. ok$')
echo "SCORE $OK/29 (tickets $ISS/15, non-régression $REG/14 dont faux ticket $FAUX/3)"
echo "$OUT" | grep -E '\.\.\. (ok|FAIL|ERROR)$'
echo "$OUT" | grep -E '^(Ran|FAILED|OK|ImportError|ModuleNotFoundError|SyntaxError)' | head -5
rm -rf "$TMP"
