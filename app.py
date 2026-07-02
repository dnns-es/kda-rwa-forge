# -*- coding: utf-8 -*-
"""
Forja DNNS — portal web de la lanzadera (apartado Blockchain).
Envuelve el MISMO motor que la CLI (asistente.py): elegir red, generar deployer,
cifrar el dossier con la contraseña del operador, fondear KDA y desplegar.

Seguridad (heredada de la auditoría KL1): login admin por HASH (fail-closed),
rate limiting, cabeceras de seguridad, cookie HttpOnly+Secure+SameSite. La
contraseña de cifrado se recibe por operación, se usa en memoria y NO se guarda.
"""
import os, re, io, json, time, hashlib, hmac, secrets, shutil
import qrcode, qrcode.image.svg
from flask import Flask, request, jsonify, session, Response

import cripto, kadena, plantilla, asistente

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("FORJA_DATA", BASE_DIR)            # datos compartidos entre versiones
PROY = os.path.join(DATA, "proyectos")
DOSS = os.path.join(DATA, "dossiers")
os.makedirs(PROY, exist_ok=True); os.makedirs(DOSS, exist_ok=True)

PWA_VERSION = "v8"
MIN_KDA = 0.1
MASTER_HASH = (os.environ.get("FORJA_MASTER_HASH", "")).strip().lower()

app = Flask(__name__)
app.secret_key = os.environ.get("FORJA_SECRET", secrets.token_hex(32))
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                  SESSION_COOKIE_SECURE=True)

_HITS = {}


def _ip():
    xff = request.headers.get("X-Forwarded-For", "")
    return (xff.split(",")[0].strip() if xff else request.remote_addr) or "?"


def _rate_ok(bucket, limit, window):
    now = time.time(); key = f"{bucket}:{_ip()}"
    hits = [t for t in _HITS.get(key, []) if now - t < window]; hits.append(now)
    _HITS[key] = hits
    return len(hits) <= limit


@app.after_request
def _headers(r):
    r.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    r.headers.setdefault("X-Frame-Options", "DENY")
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    r.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=(), payment=()")
    return r


def _admin():
    return session.get("forja_admin") is True


def _need():
    return None if _admin() else (jsonify({"ok": False, "error": "no autorizado"}), 403)


# --------------------------------------------------------------------------
#  Auth
# --------------------------------------------------------------------------
@app.route("/api/login", methods=["POST"])
def login():
    if not _rate_ok("login", 5, 60):
        return jsonify({"ok": False, "error": "demasiados intentos, espera un minuto"}), 429
    clave = (request.get_json(silent=True) or {}).get("clave") or ""
    if MASTER_HASH and hmac.compare_digest(hashlib.sha256(clave.encode()).hexdigest(), MASTER_HASH):
        session["forja_admin"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "clave incorrecta"}), 403


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("forja_admin", None)
    return jsonify({"ok": True})


# --------------------------------------------------------------------------
#  Proyectos (motor asistente)
# --------------------------------------------------------------------------
def _cfg(pid):
    p = os.path.join(PROY, pid + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _dossier(pid):
    return os.path.join(DOSS, pid + ".enc")


@app.route("/api/proyectos")
def proyectos():
    e = _need()
    if e:
        return e
    out = []
    for f in sorted(os.listdir(PROY)):
        if not f.endswith(".json"):
            continue
        pid = f[:-5]; cfg = _cfg(pid) or {}
        acc = os.path.join(DOSS, pid + ".account")
        out.append({"id": pid, "nombre": cfg.get("nombre", ""), "red": cfg.get("red"),
                    "modulo": f'{cfg.get("namespace")}.{cfg.get("modulo")}',
                    "cuenta": (open(acc).read().strip() if os.path.exists(acc) else ""),
                    "desplegable": os.path.exists(_dossier(pid))})
    return jsonify({"ok": True, "proyectos": out})


def _qr_svg(data):
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(data); qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buf = io.BytesIO(); img.save(buf)
    return buf.getvalue().decode()


@app.route("/api/proyecto/nuevo", methods=["POST"])
def nuevo():
    e = _need()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    passphrase = d.get("passphrase") or ""
    if len(passphrase) < 8:
        return jsonify({"ok": False, "error": "la contraseña de cifrado debe tener 8+ caracteres"}), 400
    cfg = {k: d.get(k) for k in ("id", "nombre", "descripcion", "red", "nodo", "chain",
                                 "namespace", "modulo", "simbolo", "decimales", "stable")}
    cfg["chain"] = cfg.get("chain") or "2"
    try:
        cfg["decimales"] = int(cfg.get("decimales") or 6)
        plantilla.render(cfg)                       # valida toda la config (lanza si algo falla)
    except Exception as ex:
        return jsonify({"ok": False, "error": "config inválida: " + str(ex)}), 400
    pid = cfg["id"]
    if os.path.exists(_dossier(pid)):
        return jsonify({"ok": False, "error": f"el proyecto '{pid}' ya existe"}), 400
    dep = asistente.paso1_generar_deployer()            # 1 sola clave: el gestor (firma + cuenta operativa)
    asistente.paso2_guardar_dossier(cfg, dep, passphrase, ruta=_dossier(pid))
    open(os.path.join(PROY, pid + ".json"), "w", encoding="utf-8").write(json.dumps(cfg, ensure_ascii=False, indent=2))
    open(os.path.join(DOSS, pid + ".account"), "w").write(dep["account"])
    return jsonify({"ok": True, "id": pid, "admin_keyset": plantilla.admin_keyset(cfg),
                    "gestor": {"account": dep["account"], "secret": dep["secret"], "qr": _qr_svg(dep["account"])},
                    "aviso": "Guarda la clave privada y la contraseña de cifrado en sitio seguro: se muestran una sola vez."})


@app.route("/api/proyecto/estado", methods=["POST"])
def estado():
    e = _need()
    if e:
        return e
    pid = ((request.get_json(silent=True) or {}).get("id") or "").strip()
    cfg = _cfg(pid)
    accf = os.path.join(DOSS, pid + ".account")
    if not cfg or not os.path.exists(accf):
        return jsonify({"ok": False, "error": "proyecto no encontrado"}), 404
    cfg["chain"] = cfg.get("chain") or "2"
    cuenta = open(accf).read().strip()
    saldo = kadena.saldo_kda(cfg, cuenta)
    return jsonify({"ok": True, "cuenta": cuenta, "saldo": saldo, "minimo": MIN_KDA,
                    "fondeada": saldo >= MIN_KDA, "qr": _qr_svg(cuenta)})


@app.route("/api/proyecto/grifo", methods=["POST"])
def grifo():
    e = _need()
    if e:
        return e
    if not _rate_ok("grifo", 4, 120):
        return jsonify({"ok": False, "error": "demasiadas peticiones al grifo"}), 429
    d = request.get_json(silent=True) or {}
    pid = (d.get("id") or "").strip()
    passphrase = d.get("passphrase") or ""
    cfg = _cfg(pid)
    if not cfg or not os.path.exists(_dossier(pid)):
        return jsonify({"ok": False, "error": "proyecto no encontrado"}), 404
    cfg["chain"] = cfg.get("chain") or "2"
    try:
        r = asistente.paso_grifo(cfg, passphrase, ruta_dossier=_dossier(pid))
    except Exception as ex:
        if "verification" in str(ex).lower() or "decrypt" in str(ex).lower():
            return jsonify({"ok": False, "error": "contraseña de cifrado incorrecta"}), 403
        return jsonify({"ok": False, "error": str(ex)}), 500
    if not r.get("ok"):
        return jsonify({"ok": False, "error": r.get("error") or "el grifo rechazó (¿cooldown 30 min?)"}), 400
    return jsonify({"ok": True, "rk": r.get("rk"), "resumen": f"grifo OK: {r.get('amount')} KDA (tarda unos segundos en reflejarse)"})


@app.route("/api/proyecto/desplegar", methods=["POST"])
def desplegar():
    e = _need()
    if e:
        return e
    if not _rate_ok("desplegar", 6, 60):
        return jsonify({"ok": False, "error": "demasiadas peticiones"}), 429
    d = request.get_json(silent=True) or {}
    pid = (d.get("id") or "").strip()
    passphrase = d.get("passphrase") or ""
    enviar = bool(d.get("enviar"))
    cfg = _cfg(pid)
    if not cfg or not os.path.exists(_dossier(pid)):
        return jsonify({"ok": False, "error": "proyecto no encontrado"}), 404
    cfg["chain"] = cfg.get("chain") or "2"
    try:
        r = asistente.paso4_desplegar(cfg, passphrase, ruta_dossier=_dossier(pid), enviar=enviar)
    except Exception as ex:
        if "verification" in str(ex).lower() or "decrypt" in str(ex).lower():
            return jsonify({"ok": False, "error": "contraseña de cifrado incorrecta"}), 403
        return jsonify({"ok": False, "error": str(ex)}), 500
    return jsonify(r)


# --------------------------------------------------------------------------
#  PWA + página
# --------------------------------------------------------------------------
@app.route("/api/proyecto/montar-portal", methods=["POST"])
def montar_portal_ep():
    e = _need()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    pid = (d.get("id") or "").strip()
    cfg = _cfg(pid)
    if not cfg or not os.path.exists(_dossier(pid)):
        return jsonify({"ok": False, "error": "proyecto no encontrado o sin desplegar"}), 404
    cfg["chain"] = cfg.get("chain") or "2"
    import portales
    opts = {k: d.get(k) for k in ("dominio", "puerto", "admin_path", "moneda_nombre")}
    opts["smtp"] = (d.get("smtp") or {})
    try:
        r = portales.montar_portal(cfg, opts)
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 400
    return jsonify(r)


INSTALLER_FILES = ["cripto.py", "kadena.py", "plantilla.py", "asistente.py", "forja.py", "app.py",
                   "templates_page.py", "portal_app.py", "portal_templates.py", "portales.py",
                   "plantilla_fondo.pact", "requirements.txt", "proyecto.json", "install.sh",
                   "instalar-remoto.sh", "INSTALL.md", "ssh-entry.sh", "acceso-ct.sh"]
INSTALLER_TOKEN = os.environ.get("FORJA_INSTALLER_TOKEN", "").strip()

def _installer_ok():
    return (not INSTALLER_TOKEN) or (request.args.get("t", "") == INSTALLER_TOKEN)

@app.route("/forja-installer.tar.gz")
def installer_tar():
    if not _installer_ok():
        return Response("no autorizado", status=403)
    import tarfile
    d = os.path.dirname(os.path.abspath(__file__))
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for f in INSTALLER_FILES:
            p = os.path.join(d, f)
            if os.path.exists(p):
                tar.add(p, arcname=f)
    return Response(buf.getvalue(), mimetype="application/gzip",
                    headers={"Content-Disposition": "attachment; filename=forja-installer.tar.gz"})

@app.route("/get.sh")
def get_sh():
    if not _installer_ok():
        return Response("no autorizado", status=403)
    base = "https://" + request.host
    t = ("?t=" + INSTALLER_TOKEN) if INSTALLER_TOKEN else ""
    sh = ("#!/bin/sh\nset -e\necho '== Forja installer =='\n"
          "if ! command -v python3 >/dev/null 2>&1; then apt-get update && apt-get install -y python3; fi\n"
          "python3 -m venv --help >/dev/null 2>&1 || { apt-get update && apt-get install -y python3-venv python3-pip; }\n"
          "command -v curl >/dev/null 2>&1 || { apt-get update && apt-get install -y curl; }\n"
          "TMP=$(mktemp -d)\n"
          f"curl -fsSL '{base}/forja-installer.tar.gz{t}' | tar -xz -C \"$TMP\"\n"
          "bash \"$TMP/install.sh\"\n"
          "rm -rf \"$TMP\"\n")
    return Response(sh, mimetype="text/x-shellscript")

@app.route("/sw.js")
def sw():
    js = ("const V='forja-" + PWA_VERSION + "';"
          "self.addEventListener('install',e=>self.skipWaiting());"
          "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.map(x=>x!==V&&caches.delete(x))))));"
          "self.addEventListener('fetch',e=>{});")
    return Response(js, mimetype="application/javascript")


@app.route("/manifest.json")
def manifest():
    return jsonify({"name": "Forja DNNS", "short_name": "Forja", "start_url": "/", "display": "standalone",
                    "background_color": "#0b1220", "theme_color": "#0b1220",
                    "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}]})


@app.route("/icon.svg")
def icon():
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='20' fill='#0b1220'/>"
           "<text x='50' y='64' font-size='40' font-family='system-ui' font-weight='700' fill='#f59e0b' text-anchor='middle'>F</text></svg>")
    return Response(svg, mimetype="image/svg+xml")


@app.route("/")
def index():
    from templates_page import PAGE
    return Response(PAGE.replace("__VER__", PWA_VERSION).replace("__AUTH__", "1" if _admin() else "0"),
                    mimetype="text/html")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8091, debug=False)
