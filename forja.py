#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forja DNNS — lanzador por línea de comandos (invocable por SSH).

Uso (desde el server o por `ssh -t host forja <cmd>`):
  forja listar                     lista los proyectos registrados
  forja nuevo <ruta.json>          registra un proyecto y genera su deployer (pide passphrase)
  forja estado <id>                saldo KDA del deployer (¿fondeado para desplegar?)
  forja saldo  <k:cuenta>          saldo KDA de cualquier cuenta
  forja desplegar <id> [--enviar]  despliega el contrato (por defecto DRY-RUN, no gasta gas)

La passphrase de cifrado NUNCA se pasa como argumento: se pide por prompt (TTY) o por stdin.
Ficheros: proyectos/<id>.json (config, sin secretos) · dossiers/<id>.enc (claves CIFRADAS) ·
dossiers/<id>.account (dirección pública del deployer, para consultar saldo sin passphrase).
"""
import os, sys, json, argparse, getpass, shutil

try:                                   # salida siempre en UTF-8 (independiente del locale del SSH)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HOME = os.path.dirname(os.path.abspath(__file__))                 # código (carpeta de la release)
DATA = os.environ.get("FORJA_DATA", HOME)                        # datos: separados del código, sobreviven a las actualizaciones
PROY = os.path.join(DATA, "proyectos")
DOSS = os.path.join(DATA, "dossiers")
MIN_KDA = 0.1     # margen para el gas del despliegue
DEFAULT_CFG = {"red": "testnet06", "nodo": "https://api.testnet.chainweb-community.org", "chain": "2"}

sys.path.insert(0, HOME)
import cripto, kadena, plantilla, asistente   # noqa: E402


def _dirs():
    os.makedirs(PROY, exist_ok=True)
    os.makedirs(DOSS, exist_ok=True)


def _cfg(pid):
    ruta = os.path.join(PROY, pid + ".json")
    if not os.path.exists(ruta):
        sys.exit(f"no existe el proyecto '{pid}' (mira: forja listar)")
    cfg = json.load(open(ruta, encoding="utf-8"))
    cfg.setdefault("chain", "2")
    return cfg


def _dossier(pid):
    return os.path.join(DOSS, pid + ".enc")


def _pedir_pass(confirmar=False):
    if sys.stdin.isatty():
        p = getpass.getpass("Contraseña de cifrado: ")
        if confirmar and getpass.getpass("Repite la contraseña: ") != p:
            sys.exit("las contraseñas no coinciden")
    else:                                   # sin TTY: leer de stdin (una linea)
        p = sys.stdin.readline().rstrip("\n")
    if not p:
        sys.exit("contraseña vacía")
    return p


def cmd_listar(a):
    _dirs()
    ids = sorted(f[:-5] for f in os.listdir(PROY) if f.endswith(".json"))
    if not ids:
        print("(sin proyectos)"); return
    for pid in ids:
        cfg = _cfg(pid)
        desplegado = "✓dossier" if os.path.exists(_dossier(pid)) else "—"
        print(f'{pid:16} {cfg.get("red"):10} {cfg["namespace"]}.{cfg["modulo"]:14} [{desplegado}]')


def cmd_nuevo(a):
    _dirs()
    cfg = json.load(open(a.ruta, encoding="utf-8"))
    plantilla.render(cfg)                   # valida la config (lanza si algo esta mal)
    pid = cfg["id"]
    if os.path.exists(_dossier(pid)):
        sys.exit(f"el proyecto '{pid}' ya tiene dossier; borra dossiers/{pid}.enc si quieres rehacerlo")
    shutil.copy(a.ruta, os.path.join(PROY, pid + ".json"))
    passphrase = _pedir_pass(confirmar=True)
    dep = asistente.paso1_generar_deployer()            # 1 sola clave: el gestor (firma + cuenta operativa)
    asistente.paso2_guardar_dossier(cfg, dep, passphrase, ruta=_dossier(pid))
    open(os.path.join(DOSS, pid + ".account"), "w").write(dep["account"])
    print("\n=== GUARDA ESTO EN SITIO SEGURO (se muestra UNA vez) ===")
    print("proyecto :", pid, "·", cfg.get("nombre", ""))
    print("red      :", cfg["red"], "· contrato:", f'{cfg["namespace"]}.{cfg["modulo"]}')
    print("gestor (firma el contrato Y recibe el dinero operativo; importar en eckoWALLET):")
    print("  cuenta :", dep["account"])
    print("  secret :", dep["secret"], "  <-- clave PRIVADA")
    print("=========================================================")
    print(f'\nLa clave va cifrada en dossiers/{pid}.enc (con tu contraseña; sin ella es ilegible).')
    print(f'Siguiente: envía KDA a la cuenta deployer y ejecuta:  forja estado {pid}')


def cmd_estado(a):
    _dirs()
    cfg = _cfg(a.id)
    acc_file = os.path.join(DOSS, a.id + ".account")
    if not os.path.exists(acc_file):
        sys.exit(f"'{a.id}' aún no tiene deployer; ejecuta: forja nuevo <ruta.json>")
    cuenta = open(acc_file).read().strip()
    est = asistente.paso3_estado_fondeo(cfg, cuenta, MIN_KDA)
    print("proyecto :", a.id, "· red:", cfg["red"])
    print("deployer :", cuenta)
    print("saldo    :", est["saldo"], "KDA")
    print("estado   :", "LISTO para desplegar" if est["fondeada"] else f'FALTA fondear (mínimo {MIN_KDA} KDA)')


def cmd_saldo(a):
    cfg = _cfg(a.proyecto) if a.proyecto else dict(DEFAULT_CFG)
    cfg.setdefault("chain", "2")
    print(kadena.saldo_kda(cfg, a.cuenta), "KDA")


def cmd_desplegar(a):
    _dirs()
    cfg = _cfg(a.id)
    if not os.path.exists(_dossier(a.id)):
        sys.exit(f"'{a.id}' no tiene dossier; ejecuta: forja nuevo <ruta.json>")
    passphrase = _pedir_pass()
    try:
        r = asistente.paso4_desplegar(cfg, passphrase, ruta_dossier=_dossier(a.id), enviar=a.enviar)
    except Exception as ex:
        if "verification" in str(ex).lower() or "decrypt" in str(ex).lower():
            sys.exit("contraseña incorrecta (no se pudo descifrar el dossier)")
        sys.exit("ERROR: " + str(ex))
    if not r.get("ok"):
        sys.exit("ERROR: " + str(r.get("error")))
    if not r.get("enviado"):
        print(f'DRY-RUN ok · contrato {r["modulo"]} ({r["lineas"]} líneas) firmado y validado, NO difundido.')
        print(f'requestKey (previo): {r["rk"]}')
        print("Para desplegar de verdad (gasta gas):  forja desplegar", a.id, "--enviar")
    elif r.get("pendiente"):
        print("enviado; pendiente de confirmación. requestKey:", r["rk"])
    else:
        print("DESPLEGADO ✓ · requestKey:", r["rk"])
        print("datos:", json.dumps(r.get("data"), ensure_ascii=False))


def cmd_grifo(a):
    _dirs()
    cfg = _cfg(a.id)
    if not os.path.exists(_dossier(a.id)):
        sys.exit(f"'{a.id}' no tiene dossier; ejecuta: forja nuevo <ruta.json>")
    passphrase = _pedir_pass()
    try:
        r = asistente.paso_grifo(cfg, passphrase, ruta_dossier=_dossier(a.id))
    except Exception as ex:
        if "verification" in str(ex).lower() or "decrypt" in str(ex).lower():
            sys.exit("contraseña incorrecta")
        sys.exit("ERROR: " + str(ex))
    if r.get("ok"):
        print(f"grifo OK: {r.get('amount')} KDA · rk:", r.get("rk"), "· tarda unos segundos. Comprueba: forja estado", a.id)
    else:
        sys.exit("el grifo rechazó: " + str(r.get("error")) + " (¿cooldown de 30 min?)")


def main():
    p = argparse.ArgumentParser(prog="forja", description="Lanzador de proyectos tokenizados DNNS")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("listar").set_defaults(func=cmd_listar)
    n = sub.add_parser("nuevo"); n.add_argument("ruta"); n.set_defaults(func=cmd_nuevo)
    e = sub.add_parser("estado"); e.add_argument("id"); e.set_defaults(func=cmd_estado)
    s = sub.add_parser("saldo"); s.add_argument("cuenta"); s.add_argument("--proyecto"); s.set_defaults(func=cmd_saldo)
    g = sub.add_parser("grifo"); g.add_argument("id"); g.set_defaults(func=cmd_grifo)
    d = sub.add_parser("desplegar"); d.add_argument("id"); d.add_argument("--enviar", action="store_true"); d.set_defaults(func=cmd_desplegar)
    a = p.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
