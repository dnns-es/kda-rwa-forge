#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Forja DNNS — autoriza a un CT cliente a invocar SOLO 'forja' por SSH.
# Se ejecuta en el HOST de la lanzadera (como root).
# Uso:   bash acceso-ct.sh "ssh-ed25519 AAAA... etiqueta-del-ct"
# Crea (si no existe) el usuario dedicado 'forja' y añade la clave con comando
# forzado. Repetible: se puede llamar una vez por cada CT cliente.
# ---------------------------------------------------------------------------
set -euo pipefail

PUB="${1:?uso: bash acceso-ct.sh \"<clave publica ssh del CT cliente>\"}"
DEST="${FORJA_DEST:-/opt/forja}"
U="${FORJA_USER:-forja}"
ENTRY="$DEST/ssh-entry.sh"

[ -f "$ENTRY" ] || { echo "ERROR: falta $ENTRY (instala Forja primero)"; exit 1; }

# usuario dedicado sin privilegios (con shell para poder correr el forced command)
id "$U" >/dev/null 2>&1 || useradd -r -d "$DEST" -s /bin/bash "$U"
chown -R "$U:$U" "$DEST"
chmod +x "$ENTRY"
install -d -o "$U" -g "$U" -m 700 "$DEST/.ssh"

AK="$DEST/.ssh/authorized_keys"
OPTS='no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty'
LINE="command=\"$ENTRY\",$OPTS $PUB"
touch "$AK"
if grep -qF "$PUB" "$AK"; then
  echo "esa clave ya estaba autorizada"
else
  echo "$LINE" >> "$AK"
  echo "clave añadida"
fi
chown "$U:$U" "$AK"; chmod 600 "$AK"
echo "OK · el CT cliente ya puede:  ssh $U@<host> <subcomando forja>"
