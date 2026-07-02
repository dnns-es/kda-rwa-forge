#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Forja DNNS — instalador de la lanzadera (Debian 12), con VERSIONES.
# Cada instalación crea una release nueva y mueve el symlink 'current'; los datos
# (proyectos/ y dossiers/) viven aparte y sobreviven a las actualizaciones.
# Idempotente y con rollback (ln -sfn releases/<anterior> current).
# Uso:   bash install.sh                       (instala en /opt/forja)
#        FORJA_DEST=/ruta FORJA_KEEP=5 bash install.sh
# ---------------------------------------------------------------------------
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${FORJA_DEST:-/opt/forja}"
BIN="${FORJA_BIN:-/usr/local/bin/forja}"
KEEP="${FORJA_KEEP:-5}"                       # releases a conservar
CODE="cripto.py kadena.py plantilla.py asistente.py forja.py app.py templates_page.py portal_app.py portal_templates.py portales.py plantilla_fondo.pact requirements.txt proyecto.json ssh-entry.sh acceso-ct.sh install.sh instalar-remoto.sh INSTALL.md"
STAMP="$(date +%Y%m%d-%H%M%S)"
REL="$DEST/releases/$STAMP"

echo "== Forja: instalando release $STAMP en $DEST =="

# 1) requisitos (probamos la creación REAL de un venv: --help no detecta que falte ensurepip)
command -v python3 >/dev/null || { echo "ERROR: falta python3"; exit 1; }
_vp="$(mktemp -d)"
if ! python3 -m venv "$_vp/probe" >/dev/null 2>&1; then
  rm -rf "$_vp"
  echo "ERROR: no se puede crear venv (falta ensurepip). Instala:  apt install -y python3-venv python3.11-venv"; exit 1
fi
rm -rf "$_vp"

# 2) rutas: release nueva + datos compartidos (sin pisar)
mkdir -p "$REL" "$DEST/proyectos" "$DEST/dossiers"

# usuario SIN privilegios para correr los portales de fondo (lo más expuesto)
id forja >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin forja 2>/dev/null || true

# 3) copiar el código a la release
for f in $CODE; do
  [ -f "$SRC/$f" ] || { echo "ERROR: falta el fuente $f"; exit 1; }
  cp -f "$SRC/$f" "$REL/$f"
done
cp -f "$SRC/ssh-entry.sh" "$DEST/ssh-entry.sh"; chmod +x "$DEST/ssh-entry.sh"   # ruta estable para authorized_keys

# 4) venv + dependencias de ESTA release
python3 -m venv "$REL/venv"
"$REL/venv/bin/pip" install -q --disable-pip-version-check -r "$REL/requirements.txt"

# 5) activar la release (symlink atómico) + comando global con datos compartidos
ln -sfn "$REL" "$DEST/current"
cat > "$BIN" <<EOF
#!/bin/sh
export FORJA_DATA="$DEST"
cd "$DEST/current" && exec "$DEST/current/venv/bin/python" "$DEST/current/forja.py" "\$@"
EOF
chmod +x "$BIN"
chmod 700 "$DEST/dossiers"

# 6) purgar releases viejas (conserva KEEP + nunca borra la activa)
CUR="$(readlink -f "$DEST/current")"
ls -1dt "$DEST"/releases/*/ 2>/dev/null | tail -n +$((KEEP+1)) | while read -r old; do
  [ "$(readlink -f "$old")" = "$CUR" ] || rm -rf "$old"
done

# 6.5) SERVICIO WEB (systemd + gunicorn en 0.0.0.0:8091). Config persistente en $DEST/forja.env.
PORT="${FORJA_PORT:-8091}"
ENVF="$DEST/forja.env"
NEWPW=""
if [ ! -f "$ENVF" ]; then
  NEWPW="Forja-$(python3 -c 'import secrets;print(secrets.token_urlsafe(9))')"
  {
    echo "FORJA_DATA=$DEST"
    echo "FORJA_SECRET=$(python3 -c 'import secrets;print(secrets.token_hex(32))')"
    echo "FORJA_MASTER_HASH=$(python3 -c 'import hashlib,sys;print(hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$NEWPW")"
  } > "$ENVF"
  chmod 600 "$ENVF"
fi
if command -v systemctl >/dev/null 2>&1; then
  cat > /etc/systemd/system/forja-web.service <<EOF
[Unit]
Description=Forja DNNS — portal web de la lanzadera
After=network.target
[Service]
WorkingDirectory=$DEST/current
EnvironmentFile=$ENVF
ExecStart=$DEST/current/venv/bin/gunicorn -w 2 --timeout 120 -b 0.0.0.0:$PORT app:app
Restart=always
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable forja-web.service >/dev/null 2>&1 || true
  systemctl restart forja-web.service
  # reiniciar los portales de proyecto para que cojan la nueva release (current)
  for _pd in "$DEST"/portales/*/; do
    [ -d "$_pd" ] || continue
    systemctl restart "forja-portal-$(basename "$_pd").service" 2>/dev/null || true
  done
fi

# 7) verificación (offline)
echo "== verificación =="
"$BIN" listar >/dev/null && echo "OK · release $STAMP activa ($("$DEST/current/venv/bin/python" --version))"
echo "current -> $(readlink "$DEST/current")"
echo "releases: $(ls -1 "$DEST/releases" | tr '\n' ' ')"
if command -v systemctl >/dev/null 2>&1; then
  sleep 1
  echo "web: $(systemctl is-active forja-web.service) · http://$(hostname -I | awk '{print $1}'):$PORT"
fi
[ -n "$NEWPW" ] && { echo "=================================================================="; echo ">>> CONTRASEÑA ADMIN del panel (se muestra UNA vez, GUÁRDALA): $NEWPW"; echo "=================================================================="; }
echo "== rollback:  ln -sfn $DEST/releases/<anterior> $DEST/current && systemctl restart forja-web =="
