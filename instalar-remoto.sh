#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Forja DNNS — instala la lanzadera en un servidor remoto por SSH (tar-over-ssh).
# Uso:   ./instalar-remoto.sh usuario@host [DEST]
# Ej:    ./instalar-remoto.sh root@192.168.5.241
#        ./instalar-remoto.sh root@192.168.5.241 /opt/forja
# ---------------------------------------------------------------------------
set -euo pipefail

HOST="${1:?uso: ./instalar-remoto.sh usuario@host [DEST]}"
DEST="${2:-/opt/forja}"
SRC="$(cd "$(dirname "$0")" && pwd)"
FILES="cripto.py kadena.py plantilla.py asistente.py forja.py app.py templates_page.py portal_app.py portal_templates.py portales.py plantilla_fondo.pact requirements.txt proyecto.json install.sh instalar-remoto.sh INSTALL.md ssh-entry.sh acceso-ct.sh"

echo "== empaquetando y enviando a $HOST:$DEST =="
tar -C "$SRC" --owner=0 --group=0 -czf - $FILES \
  | ssh "$HOST" "rm -rf /tmp/forja-src && mkdir -p /tmp/forja-src && tar -C /tmp/forja-src --no-same-owner -xzf - \
      && FORJA_DEST='$DEST' bash /tmp/forja-src/install.sh && rm -rf /tmp/forja-src"
echo "== hecho · prueba:  ssh $HOST forja listar =="
