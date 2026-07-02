#!/bin/sh
# ---------------------------------------------------------------------------
# Forja DNNS — punto de entrada para acceso restringido por SSH (forced command).
# Va referenciado en authorized_keys con command="...ssh-entry.sh". Solo deja
# ejecutar subcomandos de 'forja'; el resto se rechaza. NO evalua el comando del
# cliente (sin shell): 'set -f' desactiva globbing y no hay sustitucion → un
# 'listar; rm -rf' llega como argumentos literales a forja (argparse los rechaza).
# ---------------------------------------------------------------------------
set -f
set -- $SSH_ORIGINAL_COMMAND
if [ "$#" -eq 0 ]; then exec /usr/local/bin/forja listar; fi
case "$1" in
  listar|estado|saldo|nuevo|grifo|desplegar) exec /usr/local/bin/forja "$@" ;;
  *) echo "forja(ssh): comando no permitido: $1" >&2; exit 2 ;;
esac
