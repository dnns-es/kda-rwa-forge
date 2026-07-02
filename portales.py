# -*- coding: utf-8 -*-
"""
Forja DNNS — orquestación de portales del fondo (un servicio systemd por proyecto).

"Montar portal" para un proyecto: genera su portal.json, crea su data dir, monta el
servicio systemd `forja-portal-<id>.service` (gunicorn 1 worker, bind 0.0.0.0:puerto,
usando el código del portal en /opt/forja/current) y lo arranca. El DNS+NPM del subdominio
lo crea el operador a mano.
"""
import os, re, json, hashlib, secrets, subprocess, shutil

_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _home():
    return os.environ.get("FORJA_DATA") or "/opt/forja"

def _code_dir():
    return os.path.join(_home(), "current")

def _portales_dir():
    d = os.path.join(_home(), "portales")
    os.makedirs(d, exist_ok=True)
    return d

def _dossier(pid):
    return os.path.join(_home(), "dossiers", pid + ".enc")


def _puertos_usados():
    usados = set()
    for d in os.listdir(_portales_dir()):
        p = os.path.join(_portales_dir(), d, "portal.json")
        try:
            usados.add(int(json.load(open(p, encoding="utf-8")).get("puerto") or 0))
        except Exception:
            pass
    return usados

def _puerto_libre(desde=8092):
    usados = _puertos_usados()
    p = desde
    while p in usados:
        p += 1
    return p


def estado_portal(pid):
    """¿Hay portal montado para este proyecto? Devuelve config pública + estado del servicio."""
    p = os.path.join(_portales_dir(), pid, "portal.json")
    if not os.path.exists(p):
        return None
    cfg = json.load(open(p, encoding="utf-8"))
    activo = subprocess.run(["systemctl", "is-active", f"forja-portal-{pid}.service"],
                            capture_output=True, text=True).stdout.strip()
    return {"puerto": cfg.get("puerto"), "dominio": cfg.get("dominio"),
            "admin_path": cfg.get("admin_path"), "activo": activo}


def montar_portal(cfg_proyecto, opts):
    """Monta (o re-monta) el portal del fondo del proyecto. opts: dominio, puerto (opcional),
    admin_email, admin_pass, admin_path, moneda_nombre, smtp{...}."""
    pid = cfg_proyecto["id"]
    if not _ID.match(pid or ""):
        raise ValueError("id de proyecto invalido")
    if not os.path.exists(_dossier(pid)):
        raise RuntimeError("el proyecto no tiene dossier (deployer) — despliégalo primero")

    # conserva el puerto si el portal ya existía
    prev = estado_portal(pid)
    puerto = int(opts.get("puerto") or (prev and prev.get("puerto")) or _puerto_libre())

    base = os.path.join(_portales_dir(), pid)
    os.makedirs(os.path.join(base, "datos"), exist_ok=True)
    # Copia PRIVADA del dossier (cifrado) dentro de la carpeta del portal → el portal corre como
    # usuario SIN privilegios ('forja') y lee su propio dossier, sin acceso a la caja compartida (root).
    dossier_local = os.path.join(base, "dossier.enc")
    shutil.copy(_dossier(pid), dossier_local)

    smtp = opts.get("smtp") or {}
    revisor_pass = "kda-review-" + secrets.token_urlsafe(6)   # acceso SOLO LECTURA para revisores externos
    portal_cfg = {
        "id": pid,
        "nombre": cfg_proyecto.get("nombre") or pid,
        "simbolo": cfg_proyecto.get("simbolo") or "KL",
        "modulo_full": f'{cfg_proyecto["namespace"]}.{cfg_proyecto["modulo"]}',
        "red": cfg_proyecto.get("red"), "chain": str(cfg_proyecto.get("chain") or "2"),
        "nodo": cfg_proyecto.get("nodo"), "stable": cfg_proyecto.get("stable") or "free.kob",
        "moneda_nombre": opts.get("moneda_nombre") or "KOB",
        "dossier": dossier_local,
        "admin_path": (opts.get("admin_path") or "").strip("/"),
        "revisor_hash": hashlib.sha256(revisor_pass.encode()).hexdigest(),
        "secret": (prev is None) and secrets.token_hex(32) or _keep_secret(base),
        "puerto": puerto, "dominio": (opts.get("dominio") or "").strip(),
        "version": ((prev and _bump(base)) or 1),
        "smtp": {k: smtp.get(k) for k in ("host", "port", "user", "pass", "from", "to")},
    }
    cfgp = os.path.join(base, "portal.json")
    with open(cfgp, "w", encoding="utf-8") as f:
        json.dump(portal_cfg, f, ensure_ascii=False, indent=2)
    os.chmod(cfgp, 0o600)

    # El portal corre como usuario SIN privilegios 'forja', dueño de su carpeta (config + datos + dossier).
    subprocess.run("id forja >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin forja",
                   shell=True, check=False)
    subprocess.run(["chown", "-R", "forja:forja", base], check=False)

    svc = f"forja-portal-{pid}.service"
    unit = f"""[Unit]
Description=Forja — portal del fondo {pid}
After=network.target
[Service]
User=forja
Group=forja
WorkingDirectory={_code_dir()}
Environment=FORJA_PORTAL_CONFIG={cfgp}
Environment=FORJA_PORTAL_DATA={os.path.join(base, 'datos')}
ExecStart={_code_dir()}/venv/bin/gunicorn -w 1 --timeout 120 -b 0.0.0.0:{puerto} portal_app:app
Restart=always
[Install]
WantedBy=multi-user.target
"""
    with open(os.path.join("/etc/systemd/system", svc), "w") as f:
        f.write(unit)
    subprocess.run(["systemctl", "daemon-reload"], check=False)
    subprocess.run(["systemctl", "enable", svc], check=False)
    subprocess.run(["systemctl", "restart", svc], check=False)

    ip = (subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split() or [""])[0]
    return {"ok": True, "puerto": puerto, "servicio": svc,
            "url_interna": f"http://{ip}:{puerto}",
            "dominio": portal_cfg["dominio"], "admin_path": portal_cfg["admin_path"],
            "revisor_pass": revisor_pass}


def _keep_secret(base):
    """Conserva el secret de sesión existente al re-montar (no invalidar sesiones)."""
    try:
        return json.load(open(os.path.join(base, "portal.json"), encoding="utf-8")).get("secret") or secrets.token_hex(32)
    except Exception:
        return secrets.token_hex(32)

def _bump(base):
    try:
        return int(json.load(open(os.path.join(base, "portal.json"), encoding="utf-8")).get("version") or 1) + 1
    except Exception:
        return 1
