#!/bin/bash
# Liga o motor do Jarvis e abre a página. Feche esta janela para desligar.
cd "$(dirname "$0")" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if curl -s -o /dev/null http://127.0.0.1:8740/api/estado; then open http://localhost:8740/; exit; fi
(sleep 1; open http://localhost:8740/) &
exec python3 app/servidor.py
