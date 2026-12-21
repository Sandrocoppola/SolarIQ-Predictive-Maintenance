#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if command -v streamlit >/dev/null 2>&1; then
    exec streamlit run app.py "$@"
elif [ -x "/Library/Frameworks/Python.framework/Versions/3.13/bin/streamlit" ]; then
    exec /Library/Frameworks/Python.framework/Versions/3.13/bin/streamlit run app.py "$@"
else
    echo "Streamlit non trovato nel PATH. Installa le dipendenze con:"
    echo "  pip install -r requirements.txt"
    echo "Poi avvia con:"
    echo "  streamlit run app.py"
    exit 1
fi
