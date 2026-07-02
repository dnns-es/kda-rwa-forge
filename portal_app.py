# -*- coding: utf-8 -*-
"""
KL1 — portal del fondo inmobiliario tokenizado (RWA), JUGUETE, testnet06.
Contrato: free.kl1fund (chain 2, networkId testnet06). Stablecoin caja: free.kob.

- Portal CERRADO: sin conectar wallet no se ve nada (login = eckoWALLET).
- Miembro (no custodial): sus KL1, NAV, dividendo + CLAIM, votar, redimir.
- Admin (master ghost): whitelist+KYC, tasador, alquiler, mint, dividendo,
  votaciones, redencion. Las ACCIONES ADMIN las firma el SERVIDOR con la clave
  deployer de juguete (be0f) que gobierna el contrato -> Antonio no firma nada.
"""
import os, re, json, time, base64, hashlib, hmac, secrets, csv, io
from datetime import datetime
from decimal import Decimal, ROUND_DOWN
import smtplib
from email.message import EmailMessage
import requests
from flask import Flask, request, jsonify, Response, session, redirect
from nacl.signing import SigningKey
import cripto   # descifrado del dossier del deployer (firma admin por contraseña de sesión)

# --------------------------------------------------------------------------
#  Config
# --------------------------------------------------------------------------
# Portal PARAMETRIZADO por proyecto: toda la config viene de un portal.json (lo genera Forja
# al "Montar portal"). FORJA_PORTAL_CONFIG apunta a ese fichero; FORJA_PORTAL_DATA a los datos.
_SELF     = os.path.dirname(os.path.abspath(__file__))
CFG_PATH  = os.environ.get("FORJA_PORTAL_CONFIG", os.path.join(_SELF, "portal.json"))
_CFG      = json.load(open(CFG_PATH, encoding="utf-8"))

NODE      = _CFG.get("nodo", "https://api.testnet.chainweb-community.org")
NETWORK   = _CFG.get("red", "testnet06")
CHAIN     = str(_CFG.get("chain", "2"))
MOD       = _CFG["modulo_full"]                     # contrato del fondo, p.ej. free.kl2found
KOB       = _CFG.get("stable", "free.kob")          # token estable de la caja
KOB_NAME  = _CFG.get("moneda_nombre", "KOB")        # nombre visible del dinero
FONDO_NOMBRE  = _CFG.get("nombre", "Fondo")
FONDO_SIMBOLO = _CFG.get("simbolo", "KL")
GAS_PRICE = 0.0000001
TIMEOUT   = 25
PWA_VERSION = "p" + str(_CFG.get("version", 1))

DATA_DIR  = os.environ.get("FORJA_PORTAL_DATA", os.path.join(_SELF, "datos"))
os.makedirs(DATA_DIR, exist_ok=True)
BASE_DIR  = DATA_DIR
DOSSIER_PATH = _CFG["dossier"]                       # dossier cifrado del deployer (para firmar admin)
KYC_PATH  = os.path.join(DATA_DIR, "kyc.json")
PROP_PATH = os.path.join(DATA_DIR, "propuestas.json")
LOG_PATH  = os.path.join(DATA_DIR, "libro.jsonl")
LOCALES_PATH = os.path.join(DATA_DIR, "locales.json")
HIDDEN_PATH = os.path.join(DATA_DIR, "hidden_raises.json")

ADMIN_PATH   = (_CFG.get("admin_path", "")).strip("/")   # ruta secreta del panel admin
SMTP_CFG     = _CFG.get("smtp") or {}                     # {host,port,user,pass,from,to}
MASTER_EMAIL = _CFG.get("admin_email", "master@dnns.es")
MASTER_HASH  = (_CFG.get("admin_hash", "")).strip().lower()   # sha256 de la clave admin (fail-closed)
REVISOR_HASH = (_CFG.get("revisor_hash", "")).strip().lower() # sha256 de la clave de revisor (SOLO LECTURA)

def _check_master(email, clave):
    if (email or "").strip().lower() != MASTER_EMAIL.lower() or not MASTER_HASH:
        return False
    got = hashlib.sha256((clave or "").encode()).hexdigest()
    return hmac.compare_digest(got, MASTER_HASH)

app = Flask(__name__)
app.secret_key = _CFG.get("secret") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                  SESSION_COOKIE_SECURE=True)

@app.after_request
def _sec_headers(resp):
    resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=(), payment=()")
    return resp

# ---- Rate limiting sencillo en memoria (por IP; el portal va detrás de NPM) ----
_HITS = {}   # clave -> [timestamps]

def _client_ip():
    xff = request.headers.get("X-Forwarded-For", "")
    return (xff.split(",")[0].strip() if xff else request.remote_addr) or "?"

def _rate_ok(bucket, limit, window):
    """True si la IP no ha superado 'limit' peticiones en 'window' segundos."""
    now = time.time()
    key = f"{bucket}:{_client_ip()}"
    hits = [t for t in _HITS.get(key, []) if now - t < window]
    hits.append(now)
    _HITS[key] = hits
    return len(hits) <= limit

def _mail(asunto, cuerpo):
    """Envía un aviso por SMTP (si está configurado en portal.json). Silencioso si falla."""
    c = SMTP_CFG
    if not c.get("host") or not c.get("to"):
        return
    try:
        m = EmailMessage()
        m["Subject"] = f"[{FONDO_NOMBRE}] {asunto}"
        m["From"] = c.get("from") or c.get("user") or "noreply@dnns.es"
        m["To"] = c["to"]
        m.set_content(cuerpo)
        s = smtplib.SMTP(c["host"], int(c.get("port") or 587), timeout=10)
        try:
            s.starttls()
        except Exception:
            pass
        if c.get("user"):
            s.login(c["user"], c.get("pass") or "")
        s.send_message(m)
        s.quit()
    except Exception:
        pass

# --------------------------------------------------------------------------
#  Utilidades on-chain
# --------------------------------------------------------------------------
def _num(v):
    """Importe Pact ({'decimal':..}/{'int':..}/num) -> float."""
    if isinstance(v, dict):
        v = v.get("decimal", v.get("int"))
    try:
        return float(v)
    except Exception:
        return v

def _base():
    return f"{NODE.rstrip('/')}/chainweb/0.0/{NETWORK}/chain/{CHAIN}/pact/api/v1"

def _local(code):
    """Lectura pura (sin gas, sin firma)."""
    cmd = {"networkId": NETWORK, "payload": {"exec": {"code": code, "data": {}}},
           "signers": [], "meta": {"chainId": CHAIN, "sender": "", "gasLimit": 150000,
           "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "kl1-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    h = base64.urlsafe_b64encode(hashlib.blake2b(s.encode(), digest_size=32).digest()).decode().rstrip("=")
    r = requests.post(_base() + "/local?signatureVerification=false&preflight=false",
                      json={"cmd": s, "hash": h, "sigs": []}, timeout=TIMEOUT)
    r.raise_for_status()
    return (r.json() or {}).get("result") or {}

def _read(code):
    """Lectura -> data (o None si falla)."""
    res = _local(code)
    return res.get("data") if res.get("status") == "success" else None

# ---- Firma admin por CONTRASEÑA DE SESIÓN (no hay clave suelta en disco) -----------------
# El admin, al entrar al panel, mete la contraseña de cifrado; se descifra el dossier del
# deployer y la clave queda SOLO en memoria del proceso (1 worker) durante la sesión. Al
# reiniciar el servicio o cerrar sesión, se re-pide. Resuelve el hallazgo [WEB1] de la auditoría.
_UNLOCKED = {"pub": None, "sec": None}

def _unlock(passphrase):
    d = cripto.descifrar(json.load(open(DOSSIER_PATH, encoding="utf-8")), passphrase)
    dep = d["deployer"]
    _UNLOCKED["pub"], _UNLOCKED["sec"] = dep["public"], dep["secret"]

def _lock():
    _UNLOCKED["pub"] = _UNLOCKED["sec"] = None

def _deployer():
    if not _UNLOCKED["sec"]:
        raise RuntimeError("panel bloqueado: entra de nuevo con la contraseña de cifrado")
    return _UNLOCKED["pub"], _UNLOCKED["sec"]

def _empresa():
    """La empresa (titular + gestora + admin) = la MISMA clave del deployer. Una sola."""
    return _deployer()

def _empresa_acct():
    return "k:" + _empresa()[0]

def _cap(name, args):
    return {"name": name, "args": args}

def _pd(x):
    """Literal decimal de Pact (SIEMPRE con punto: 1000 -> '1000.0'). Sin punto,
    Pact lo lee como entero y falla el type-check (esperaba decimal)."""
    s = str(Decimal(str(x)))
    return s if "." in s else s + ".0"

def _send_server(code, clist, data=None, gas=150000):
    """Firma con la clave deployer (be0f) y envia; hace poll. {ok, rk, data|error}."""
    pub, sec = _deployer()
    cmd = {"networkId": NETWORK, "payload": {"exec": {"code": code, "data": data or {}}},
           "signers": [{"pubKey": pub, "clist": clist}] if clist else [{"pubKey": pub}],
           "meta": {"chainId": CHAIN, "sender": "k:" + pub, "gasLimit": gas,
           "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "kl1srv-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    digest = hashlib.blake2b(s.encode(), digest_size=32).digest()
    rk = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    sig = SigningKey(bytes.fromhex(sec)).sign(digest).signature.hex()
    r = requests.post(_base() + "/send", json={"cmds": [{"cmd": s, "hash": rk, "sigs": [{"sig": sig}]}]},
                      timeout=TIMEOUT)
    if r.status_code >= 400:
        return {"ok": False, "error": "el nodo rechazo la tx: " + r.text[:200]}
    rk = (r.json().get("requestKeys") or [rk])[0]
    for _ in range(20):
        time.sleep(2)
        try:
            ent = (requests.post(_base() + "/poll", json={"requestKeys": [rk]}, timeout=TIMEOUT).json() or {}).get(rk)
        except Exception:
            continue
        if ent:
            res = ent.get("result") or {}
            if res.get("status") == "success":
                return {"ok": True, "rk": rk, "data": res.get("data")}
            return {"ok": False, "rk": rk, "error": res.get("error")}
    return {"ok": True, "rk": rk, "pendiente": True}

def _send_multi(code, signers, data=None, gas=150000):
    """Como _send_server pero con VARIOS firmantes (cada uno con su clist). El
    PRIMERO paga el gas (sender). signers = [{'pub','sec','clist'}, ...]."""
    sender = "k:" + signers[0]["pub"]
    cmd = {"networkId": NETWORK, "payload": {"exec": {"code": code, "data": data or {}}},
           "signers": [{"pubKey": s["pub"], "clist": s["clist"]} for s in signers],
           "meta": {"chainId": CHAIN, "sender": sender, "gasLimit": gas,
           "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "kl1srv-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    digest = hashlib.blake2b(s.encode(), digest_size=32).digest()
    rk = base64.urlsafe_b64encode(digest).decode().rstrip("=")
    sigs = [{"sig": SigningKey(bytes.fromhex(sg["sec"])).sign(digest).signature.hex()} for sg in signers]
    r = requests.post(_base() + "/send", json={"cmds": [{"cmd": s, "hash": rk, "sigs": sigs}]}, timeout=TIMEOUT)
    if r.status_code >= 400:
        return {"ok": False, "error": "el nodo rechazo la tx: " + r.text[:200]}
    rk = (r.json().get("requestKeys") or [rk])[0]
    for _ in range(20):
        time.sleep(2)
        try:
            ent = (requests.post(_base() + "/poll", json={"requestKeys": [rk]}, timeout=TIMEOUT).json() or {}).get(rk)
        except Exception:
            continue
        if ent:
            res = ent.get("result") or {}
            if res.get("status") == "success":
                return {"ok": True, "rk": rk, "data": res.get("data")}
            return {"ok": False, "rk": rk, "error": res.get("error")}
    return {"ok": True, "rk": rk, "pendiente": True}

def _pub_de(wallet):
    """pubkey (64 hex) de una cuenta k:. None si no valida."""
    w = (wallet or "").strip()
    pk = w[2:] if w.startswith("k:") else w
    pk = pk.lower()
    return pk if re.fullmatch(r"[0-9a-f]{64}", pk) else None

def _valid_id(s):
    """id de preventa/propuesta seguro para interpolar en codigo Pact."""
    s = (s or "").strip()
    return s if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", s) else None

def _poll_success(rk):
    """True si el requestKey existe on-chain y su resultado fue success."""
    rk = (rk or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,64}", rk):
        return False
    try:
        ent = (requests.post(_base() + "/poll", json={"requestKeys": [rk]}, timeout=TIMEOUT).json() or {}).get(rk)
    except Exception:
        return False
    return bool(ent) and (ent.get("result") or {}).get("status") == "success"

def _ks(wallet):
    return {"keys": [_pub_de(wallet)], "pred": "keys-all"}

def _log(accion, detalle):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": int(time.time()), "accion": accion, "detalle": detalle}) + "\n")
    except Exception:
        pass

def _load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default

def _save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)

ADMIN_TIMEOUT = 600   # 10 min de inactividad -> se cierra la sesión y se BLOQUEA la llave en memoria

def _es_admin():
    if session.get("kl1_admin") is not True:
        return False
    if time.time() - session.get("ts", 0) > ADMIN_TIMEOUT:
        session.pop("kl1_admin", None)
        _lock()                       # borra la llave descifrada de la memoria del proceso
        return False
    session["ts"] = time.time()       # ventana deslizante: cada acción del gestor renueva los 10 min
    return True

# --------------------------------------------------------------------------
#  API pública (lecturas)
# --------------------------------------------------------------------------
@app.route("/api/fondo")
def api_fondo():
    f = _read(f"({MOD}.get-fund)") or {}
    nav = _read(f"({MOD}.get-nav)")
    caja_kob = _read(f"({MOD}.caja-kob)")
    return jsonify({
        "supply": _num(f.get("supply")), "valor_inmuebles": _num(f.get("valor-inmuebles")),
        "caja": _num(f.get("caja")), "nav": _num(nav),
        "caja_kob": _num(caja_kob), "cuenta_caja": _read(f"({MOD}.caja-account)"),
        "redemption_open": f.get("redemption-open"), "redeem_price": _num(f.get("redeem-price")),
        "raise_open": f.get("raise-open"), "raise_target": _num(f.get("raise-target")),
        "raise_raised": _num(f.get("raise-raised")),
    })

@app.route("/api/cuenta")
def api_cuenta():
    w = (request.args.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta k: invalida"}), 400
    bal = _read(f'({MOD}.get-balance "{w}")')
    pend = _read(f'({MOD}.pending-dividend "{w}")')
    appr = _read(f'({MOD}.approved? "{w}")')
    return jsonify({"ok": True, "balance": _num(bal) if bal is not None else 0,
                    "pending": _num(pend) if pend is not None else 0, "approved": bool(appr)})

@app.route("/api/emitir", methods=["POST"])
def api_emitir():
    """Envia al nodo una tx YA firmada por la wallet del miembro."""
    d = request.get_json(silent=True) or {}
    firmado = d.get("signed")
    if not isinstance(firmado, dict) or not (firmado.get("cmd") or firmado.get("hash")):
        return jsonify({"ok": False, "error": "falta la tx firmada"}), 400
    try:
        r = requests.post(_base() + "/send", json={"cmds": [firmado]}, timeout=TIMEOUT)
        if r.status_code >= 400:
            return jsonify({"ok": False, "error": "el nodo rechazo: " + r.text[:200]}), 502
        rk = (r.json().get("requestKeys") or [None])[0]
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    return jsonify({"ok": bool(rk), "request_key": rk})

@app.route("/api/estado")
def api_estado():
    rk = (request.args.get("rk") or "").strip()
    if not rk:
        return jsonify({"ok": False, "error": "falta rk"}), 400
    try:
        ent = (requests.post(_base() + "/poll", json={"requestKeys": [rk]}, timeout=TIMEOUT).json() or {}).get(rk)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 502
    if not ent:
        return jsonify({"ok": True, "estado": "pendiente"})
    res = ent.get("result") or {}
    if res.get("status") == "success":
        return jsonify({"ok": True, "estado": "ok", "datos": res.get("data")})
    return jsonify({"ok": True, "estado": "fallo", "error": res.get("error")})

# --------------------------------------------------------------------------
#  Miembro: claim (permissionless -> lo envia el servidor, gas be0f)
# --------------------------------------------------------------------------
@app.route("/api/claim", methods=["POST"])
def api_claim():
    if not _rate_ok("claim", 10, 60):
        return jsonify({"ok": False, "error": "demasiadas peticiones, espera un momento"}), 429
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta invalida"}), 400
    # Precheck: no quemar gas de be0f en una tx que va a fallar por no haber pendiente.
    pend = _num(_read(f'({MOD}.pending-dividend "{w}")')) or 0
    if not pend or pend <= 0:
        return jsonify({"ok": False, "error": "no tienes dividendo pendiente"}), 400
    res = _send_server(f'({MOD}.claim-dividend "{w}")', None)
    if res.get("ok"):
        _log("claim", {"wallet": w, "rk": res.get("rk")})
    return jsonify(res)

# --------------------------------------------------------------------------
#  Miembro: voto y redencion (firma el titular en eckoWALLET, cap OWNER)
# --------------------------------------------------------------------------
def _signing(code, data, caps, wallet, gas=150000):
    pk = _pub_de(wallet)
    return {"pactCode": code, "envData": data, "caps": caps, "sender": wallet,
            "chainId": CHAIN, "gasLimit": gas, "gasPrice": GAS_PRICE, "ttl": 600,
            "signingPubKey": pk, "networkId": NETWORK, "nonce": "kl1-" + str(int(time.time() * 1000))}

@app.route("/api/voto/preparar", methods=["POST"])
def api_voto_preparar():
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip(); pid = _valid_id(d.get("id")); op = (d.get("opcion") or "").strip()
    if not (_pub_de(w) and pid and op) or '"' in op or "\\" in op:
        return jsonify({"ok": False, "error": "faltan datos o son invalidos"}), 400
    code = f'({MOD}.vote "{pid}" "{w}" "{op}")'
    caps = [{"role": "Gas", "description": "Pagar gas", "cap": _cap("coin.GAS", [])},
            {"role": "Voto", "description": "Votar como titular", "cap": _cap(f"{MOD}.OWNER", [w])}]
    return jsonify({"ok": True, "signingCmd": _signing(code, {}, caps, w), "network_id": NETWORK})

@app.route("/api/comprar/preparar", methods=["POST"])
def api_comprar_preparar():
    """Compra primaria: el socio paga KOB a la caja y recibe KL1 a NAV (firma el socio)."""
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta k: invalida"}), 400
    try:
        amount = Decimal(str(d.get("amount")))
    except Exception:
        return jsonify({"ok": False, "error": "amount invalido"}), 400
    if amount <= 0:
        return jsonify({"ok": False, "error": "amount > 0"}), 400
    rid = _valid_id(d.get("id"))
    if not rid:
        return jsonify({"ok": False, "error": "preventa invalida"}), 400
    caja = _read(f"({MOD}.caja-account)")
    code = f'({MOD}.buy-shares "{w}" (read-keyset "g") "{rid}" {_pd(amount)})'
    caps = [{"role": "Gas", "description": "Pagar gas", "cap": _cap("coin.GAS", [])},
            {"role": "Pagar KOB", "description": "Pagar las participaciones",
             "cap": _cap(f"{KOB}.TRANSFER", [w, caja, {"decimal": str(amount)}])}]
    return jsonify({"ok": True, "signingCmd": _signing(code, {"g": _ks(w)}, caps, w), "network_id": NETWORK})

@app.route("/api/redimir/preparar", methods=["POST"])
def api_redimir_preparar():
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta invalida"}), 400
    code = f'({MOD}.redeem "{w}")'
    caps = [{"role": "Gas", "description": "Pagar gas", "cap": _cap("coin.GAS", [])},
            {"role": "Redimir", "description": "Redimir tus KL1", "cap": _cap(f"{MOD}.OWNER", [w])}]
    return jsonify({"ok": True, "signingCmd": _signing(code, {}, caps, w), "network_id": NETWORK})

# --------------------------------------------------------------------------
#  Propuestas / votaciones (lectura)
# --------------------------------------------------------------------------
@app.route("/api/propuestas")
def api_propuestas():
    ids = _load_json(PROP_PATH, [])
    out = []
    for pid in ids:
        p = _read(f'({MOD}.get-proposal "{pid}")')
        if not p:
            continue
        opts = p.get("options") or []
        tally = {}
        for op in opts:
            tally[op] = _num(_read(f'({MOD}.get-tally "{pid}" "{op}")')) or 0
        dl = p.get("deadline")
        out.append({"id": pid, "description": p.get("description"), "options": opts,
                    "status": p.get("status"), "deadline": (dl.get("time") if isinstance(dl, dict) else dl),
                    "tally": tally})
    return jsonify({"ok": True, "propuestas": out})

_CONCEPTO = {
    "alquiler": "Ingreso por alquiler", "gasto": "Gasto", "dividendo": "Reparto de dividendos",
    "tasar": "Revalorización (tasación)", "whitelist": "Alta/baja de socio (lista blanca)",
    "mint": "Emisión de KL1", "preventa-abrir": "Apertura de preventa", "preventa-cerrar": "Cierre de preventa",
    "comprar-local": "Compra de local", "compra": "Compra de participaciones (KL1)", "voto": "Voto",
}
# ingreso (entra dinero al fondo) / gasto (sale) — para el signo contable
_SALIDA = {"gasto", "dividendo", "comprar-local"}
_ENTRADA = {"alquiler", "compra"}

def _leer_libro():
    try:
        lines = open(LOG_PATH, encoding="utf-8").read().strip().splitlines()
    except Exception:
        lines = []
    return [json.loads(x) for x in lines if x.strip()]

CAJA_ETQ = "Caja del fondo"

def _wshort(x):
    return (x[:10] + "…" + x[-4:]) if isinstance(x, str) and len(x) > 16 else (x or "")

def _flujo(accion, d):
    """De dónde viene → a dónde va el dinero de cada movimiento (para el libro)."""
    if accion == "compra":        return (_wshort(d.get("wallet")), CAJA_ETQ)      # socio -> caja
    if accion == "alquiler":      return (_wshort(d.get("desde")) or "Gestor", CAJA_ETQ)
    if accion == "gasto":         return (CAJA_ETQ, _wshort(d.get("to")))
    if accion == "comprar-local": return (CAJA_ETQ, _wshort(d.get("destino")) or "Gestor/vendedor")
    if accion == "dividendo":     return (CAJA_ETQ, f"Socios ({len(d.get('repartos') or [])})")
    if accion == "mint":          return ("(emisión)", _wshort(d.get("wallet")))
    return ("", "")

def _vista(r):
    """Convierte un apunte crudo en algo legible (fecha, concepto, importe, de→a, nota, tx)."""
    d = r.get("detalle") or {}
    imp = d.get("amount") or d.get("total") or d.get("valor") or d.get("precio") or ""
    signo = "-" if r["accion"] in _SALIDA else ("+" if r["accion"] in _ENTRADA else "")
    de, a = _flujo(r["accion"], d)
    return {"ts": r["ts"],
            "fecha": datetime.fromtimestamp(r["ts"]).strftime("%d/%m/%Y %H:%M"),
            "concepto": _CONCEPTO.get(r["accion"], r["accion"]),
            "importe": (str(imp) if imp != "" else ""), "signo": signo,
            "de": de, "a": a,
            "nota": d.get("nota", ""), "rk": d.get("rk", ""), "accion": r["accion"], "detalle": d}

@app.route("/api/libro")
def api_libro():
    """Libro de registros legible (el indexador de testnet esta caido; servimos el log propio)."""
    reg = [_vista(r) for r in _leer_libro()][-200:][::-1]
    return jsonify({"ok": True, "registro": reg})

@app.route("/api/registro", methods=["POST"])
def api_registro():
    """El front registra una accion del socio (compra/voto) tras confirmarse, para el libro."""
    d = request.get_json(silent=True) or {}
    acc = (d.get("accion") or "").strip()
    if acc not in ("compra", "voto"):
        return jsonify({"ok": False}), 400
    # Integridad del libro: solo se apunta lo que de VERDAD ocurrio en la cadena.
    # Exige un requestKey real cuya tx haya sido success (si no, cualquiera colaria apuntes falsos).
    if not _poll_success(d.get("rk")):
        return jsonify({"ok": False, "error": "rk no confirmado en la cadena"}), 400
    if not _pub_de(d.get("wallet") or ""):
        return jsonify({"ok": False, "error": "wallet invalida"}), 400
    det = {k: d.get(k) for k in ("wallet", "id", "amount", "opcion", "rk") if d.get(k) is not None}
    _log(acc, det)
    return jsonify({"ok": True})

def _csv(rows, headers, filename):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(headers)
    w.writerows(rows)
    return Response("﻿" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})

@app.route("/api/libro/descargar")
def api_libro_descargar():
    """Libro completo en CSV (para Hacienda / cualquier socio). Requiere admin."""
    e = _need_admin()
    if e:
        return e
    rows = []
    for r in _leer_libro():
        v = _vista(r)
        rows.append([v["fecha"], v["concepto"], v["signo"] + v["importe"], v["nota"],
                     json.dumps(v["detalle"], ensure_ascii=False), v["rk"]])
    return _csv(rows, ["Fecha", "Concepto", "Importe (KOB)", "Nota", "Detalle", "requestKey"], "libro-kl1.csv")

@app.route("/api/fiscalidad")
def api_fiscalidad():
    """La fiscalidad individual de un socio: sus compras de KL1 y dividendos cobrados."""
    w = (request.args.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta invalida"}), 400
    rows = []
    for r in _leer_libro():
        d = r.get("detalle") or {}
        f = datetime.fromtimestamp(r["ts"]).strftime("%d/%m/%Y %H:%M")
        if r["accion"] == "compra" and d.get("wallet") == w:
            rows.append([f, "Compra de participaciones (KL1)", "-" + str(d.get("amount", "")), "inversión", d.get("rk", "")])
        if r["accion"] == "dividendo":
            for rep in (d.get("repartos") or []):
                if rep.get("socio") == w:
                    rows.append([f, "Dividendo cobrado", "+" + str(rep.get("kob", "")), "rendimiento", ""])
    if request.args.get("csv"):
        return _csv(rows, ["Fecha", "Concepto", "Importe (KOB)", "Tipo", "requestKey"], "fiscalidad-kl1.csv")
    return jsonify({"ok": True, "movimientos": rows})

# --------------------------------------------------------------------------
#  Admin (master ghost) — el servidor firma con be0f
# --------------------------------------------------------------------------
@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    if not _rate_ok("login", 5, 60):
        _log("login-bloqueado", {"ip": _client_ip()})
        return jsonify({"ok": False, "error": "demasiados intentos, espera un minuto"}), 429
    d = request.get_json(silent=True) or {}
    clave = d.get("clave") or d.get("passphrase") or ""
    # REVISOR (solo lectura): su contraseña NO desbloquea la clave → puede mirar pero no firmar.
    if REVISOR_HASH and hmac.compare_digest(hashlib.sha256(clave.encode()).hexdigest(), REVISOR_HASH):
        session["kl1_admin"] = True; session["rol"] = "revisor"; session["ts"] = time.time()
        return jsonify({"ok": True, "rol": "revisor"})
    # GESTOR: la contraseña de cifrado descifra la clave (y desbloquea la firma).
    try:
        _unlock(clave)
    except Exception:
        _log("login-fallido", {"ip": _client_ip()})
        return jsonify({"ok": False, "error": "contraseña incorrecta"}), 403
    session["kl1_admin"] = True; session["rol"] = "gestor"; session["ts"] = time.time()
    return jsonify({"ok": True, "rol": "gestor"})

@app.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("kl1_admin", None)
    _lock()
    return jsonify({"ok": True})

def _need_admin():
    return None if _es_admin() else (jsonify({"ok": False, "error": "no autorizado"}), 403)

@app.route("/api/admin/whitelist", methods=["POST"])
def admin_whitelist():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip(); appr = bool(d.get("approved"))
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta k: invalida"}), 400
    res = _send_server(f'({MOD}.set-whitelist "{w}" {"true" if appr else "false"})',
                       [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        kyc = _load_json(KYC_PATH, {})
        if appr:
            kyc[w] = {"dni": (d.get("dni") or "").strip(), "nombre": (d.get("nombre") or "").strip()}
        else:
            kyc.pop(w, None)
        _save_json(KYC_PATH, kyc)
        _log("whitelist", {"wallet": w, "approved": appr, "rk": res.get("rk")})
        _mail("Alta/baja de socio" if appr else "Baja de socio",
              f"Wallet {w} {'aprobada' if appr else 'revocada'} en la lista blanca.")
    return jsonify(res)

@app.route("/api/admin/kyc")
def admin_kyc():
    e = _need_admin()
    if e:
        return e
    return jsonify({"ok": True, "kyc": _load_json(KYC_PATH, {})})

@app.route("/api/admin/whitelist-list")
def admin_whitelist_list():
    e = _need_admin()
    if e:
        return e
    lst = _read(f"({MOD}.list-whitelist)") or []
    kyc = _load_json(KYC_PATH, {})
    out = []
    for it in lst:
        w = it.get("account")
        info = kyc.get(w, {})
        out.append({"account": w, "approved": bool(it.get("approved")),
                    "dni": info.get("dni", ""), "nombre": info.get("nombre", "")})
    return jsonify({"ok": True, "lista": out})

@app.route("/api/admin/cuentas")
def admin_cuentas():
    e = _need_admin()
    if e:
        return e

    def kl1_bal(a):
        v = _read(f'({MOD}.get-balance "{a}")')
        return _num(v) if v is not None else None

    def kob_bal(a):
        v = _read(f'({KOB}.get-balance "{a}")')
        return _num(v) if v is not None else None

    admin = "k:" + _deployer()[0]
    caja = _read(f"({MOD}.caja-account)")
    cuentas = [
        {"rol": "Cuenta de la empresa (fondo)", "tipo": "unica cuenta de dinero", "address": caja,
         "kl1": None, "kob": kob_bal(caja),
         "expl": "AQUI vive TODO el dinero del fondo. ENTRAN los ingresos (ventas de KL1 y alquiler) y "
                 "SALEN los gastos, los dividendos (repartidos por % a cada socio) y el pago del local "
                 "(cuando la preventa llega al 100%). Esta a la vista de todos on-chain. La gestiona la "
                 "empresa, pero el dinero vive AQUI, no en ninguna llave: es la unica cuenta de dinero."},
    ]
    return jsonify({"ok": True, "cuentas": cuentas})

@app.route("/api/admin/tasar", methods=["POST"])
def admin_tasar():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    try:
        val = Decimal(str(d.get("valor")))
    except Exception:
        return jsonify({"ok": False, "error": "valor invalido"}), 400
    res = _send_server(f'({MOD}.set-valor-inmuebles {_pd(val)})', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        _log("tasar", {"valor": str(val), "rk": res.get("rk")})
    return jsonify(res)

@app.route("/api/admin/kob", methods=["POST"])
def admin_kob():
    """Acuña KOB de juguete a la cuenta de la gestora (k:be0f) para depositar alquiler."""
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    epub, _ = _empresa()
    amount = Decimal(str(d.get("amount", "0")))
    if amount <= 0:
        return jsonify({"ok": False, "error": "amount > 0"}), 400
    res = _send_server(f'({KOB}.mint "k:{epub}" (read-keyset "g") {_pd(amount)})',
                       [_cap("coin.GAS", [])], data={"g": {"keys": [epub], "pred": "keys-all"}})
    return jsonify(res)

@app.route("/api/admin/alquiler", methods=["POST"])
def admin_alquiler():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    bpub, bsec = _deployer()
    epub, esec = _empresa()
    gest = "k:" + epub                       # el alquiler sale de la cuenta de empresa
    caja = _read(f"({MOD}.caja-account)")
    try:
        amount = Decimal(str(d.get("amount")))
    except Exception:
        return jsonify({"ok": False, "error": "amount invalido"}), 400
    nota = (d.get("nota") or "").replace('"', "'")
    code = f'({MOD}.deposit-rent "{gest}" {_pd(amount)} "{nota}")'
    # la empresa (be0f) firma todo: ADMIN + traspaso de su KOB a la caja + gas
    clist = [_cap(f"{MOD}.ADMIN", []), _cap(f"{KOB}.TRANSFER", [gest, caja, {"decimal": str(amount)}]), _cap("coin.GAS", [])]
    res = _send_server(code, clist)
    if res.get("ok"):
        _log("alquiler", {"desde": gest, "amount": str(amount), "nota": nota, "rk": res.get("rk")})
    return jsonify(res)

@app.route("/api/admin/gasto", methods=["POST"])
def admin_gasto():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    to = (d.get("to") or "").strip()
    if not to:
        to = _empresa_acct()          # por defecto, el gasto va a la cuenta de empresa
    if not _pub_de(to):
        return jsonify({"ok": False, "error": "destino k: invalido"}), 400
    try:
        amount = Decimal(str(d.get("amount")))
    except Exception:
        return jsonify({"ok": False, "error": "amount invalido"}), 400
    nota = (d.get("nota") or "").replace('"', "'")
    code = f'({MOD}.pay-expense "{to}" {_pd(amount)} "{nota}")'
    res = _send_server(code, [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])], data={"payee": _ks(to)})
    if res.get("ok"):
        _log("gasto", {"to": to, "amount": str(amount), "nota": nota, "rk": res.get("rk")})
    return jsonify(res)

@app.route("/api/admin/mint", methods=["POST"])
def admin_mint():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    w = (d.get("wallet") or "").strip()
    if not _pub_de(w):
        return jsonify({"ok": False, "error": "cuenta k: invalida"}), 400
    try:
        val = Decimal(str(d.get("value_in")))
    except Exception:
        return jsonify({"ok": False, "error": "value_in invalido"}), 400
    code = f'({MOD}.mint-at-nav "{w}" (read-keyset "h") {_pd(val)})'
    res = _send_server(code, [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])], data={"h": _ks(w)})
    if res.get("ok"):
        _log("mint", {"wallet": w, "value_in": str(val), "rk": res.get("rk")})
    return jsonify(res)

_META_KEYS = ("nombre", "direccion", "tipo", "estado", "superficie", "renta", "rentabilidad", "descripcion",
              "precio_local", "c_notaria", "c_abogado", "c_gestoria", "c_impuestos", "c_otros")

@app.route("/api/preventas")
def api_preventas():
    raws = _read(f"({MOD}.list-raises)") or []
    meta = _load_json(LOCALES_PATH, {})
    hidden = set(_load_json(HIDDEN_PATH, []))
    out = []
    for r in raws:
        rid = r.get("id")
        if rid in hidden:
            continue
        t = _num(r.get("target")) or 0
        rr = _num(r.get("raised")) or 0
        m = meta.get(rid, {})
        out.append({"id": rid, "target": t, "raised": rr, "status": r.get("status"),
                    "pct": (rr / t * 100 if t else 0), "comprado": bool(m.get("comprado")),
                    **{k: m.get(k, "") for k in _META_KEYS}})
    out.sort(key=lambda x: (x["status"] != "open", x["id"]))
    return jsonify({"ok": True, "preventas": out})

@app.route("/api/admin/preventa", methods=["POST"])
def admin_preventa():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    rid = _valid_id(d.get("id"))
    if not rid:
        return jsonify({"ok": False, "error": "ID de preventa invalido (usa letras, numeros, - o _)"}), 400
    meta = _load_json(LOCALES_PATH, {})
    if d.get("cerrar"):
        res = _send_server(f'({MOD}.close-raise "{rid}")', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
        if res.get("ok"):
            _log("preventa-cerrar", {"id": rid})
        return jsonify(res)
    if d.get("edit"):                       # solo metadatos off-chain
        meta[rid] = {k: (d.get(k) or "").strip() for k in _META_KEYS}
        _save_json(LOCALES_PATH, meta)
        return jsonify({"ok": True})
    if not rid:
        return jsonify({"ok": False, "error": "falta el ID"}), 400
    try:
        target = Decimal(str(d.get("target")))
    except Exception:
        return jsonify({"ok": False, "error": "objetivo invalido"}), 400
    # Si el ID ya existe on-chain (Pact no borra filas): reabrir si no tiene dinero;
    # si ya recaudó algo, bloquear para no pisar una preventa viva.
    existentes = {r.get("id") for r in (_read(f"({MOD}.list-raises)") or [])}
    if rid in existentes:
        r = _read(f'({MOD}.get-raise "{rid}")') or {}
        raised = _num(r.get("raised")) or 0
        if raised > 0:
            return jsonify({"ok": False, "error": f"Ya hay una preventa con el ID '{rid}' que ya recaudó dinero. Usa otro ID."}), 400
        res = _send_server(f'({MOD}.reopen-raise "{rid}" {_pd(target)})', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    else:
        res = _send_server(f'({MOD}.open-raise "{rid}" {_pd(target)})', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        meta[rid] = {k: (d.get(k) or "").strip() for k in _META_KEYS}
        _save_json(LOCALES_PATH, meta)
        hidden = set(_load_json(HIDDEN_PATH, []))       # des-ocultar si estaba borrada
        hidden.discard(rid)
        _save_json(HIDDEN_PATH, list(hidden))
        _log("preventa-abrir", {"id": rid, "target": str(target), "rk": res.get("rk")})
    return jsonify(res)

@app.route("/api/admin/borrar-preventa", methods=["POST"])
def admin_borrar_preventa():
    """Borra (oculta) una preventa: la cierra on-chain si estaba abierta, la oculta
    de la UI (on-chain no se puede borrar [G10]) y quita sus datos off-chain."""
    e = _need_admin()
    if e:
        return e
    rid = _valid_id((request.get_json(silent=True) or {}).get("id"))
    if not rid:
        return jsonify({"ok": False, "error": "id invalido"}), 400
    r = _read(f'({MOD}.get-raise "{rid}")')
    if r and r.get("status") == "open":
        _send_server(f'({MOD}.close-raise "{rid}")', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    hidden = set(_load_json(HIDDEN_PATH, []))
    hidden.add(rid)
    _save_json(HIDDEN_PATH, list(hidden))
    meta = _load_json(LOCALES_PATH, {})
    meta.pop(rid, None)
    _save_json(LOCALES_PATH, meta)
    _log("borrar-preventa", {"id": rid})
    return jsonify({"ok": True})

@app.route("/api/admin/comprar-local", methods=["POST"])
def admin_comprar_local():
    """Ejecuta la compra del local de una preventa completada: paga precio+gastos
    desde la caja y sube valor-inmuebles por el precio (los gastos son coste, no activo)."""
    e = _need_admin()
    if e:
        return e
    d0 = request.get_json(silent=True) or {}
    rid = _valid_id(d0.get("id"))
    if not rid:
        return jsonify({"ok": False, "error": "id invalido"}), 400
    meta = _load_json(LOCALES_PATH, {})
    m = meta.get(rid, {})
    if m.get("comprado"):
        return jsonify({"ok": False, "error": "este local ya se compró"}), 400

    def g(k):
        try:
            return Decimal(str(m.get(k) or 0))
        except Exception:
            return Decimal(0)
    precio = g("precio_local")
    gastos = g("c_notaria") + g("c_abogado") + g("c_gestoria") + g("c_impuestos") + g("c_otros")
    if precio <= 0:
        return jsonify({"ok": False, "error": "la preventa no tiene precio de local"}), 400
    # Destino del PRECIO del local: por defecto la wallet del gestor (para pasar a €); o la
    # wallet del vendedor si cobra en USDC (se le envía directo, queda registrado on-chain).
    destino = (d0.get("destino") or "").strip()
    seller = destino if _pub_de(destino) else _empresa_acct()
    r1 = _send_server(f'({MOD}.acquire-property "{seller}" {_pd(precio)} "compra {rid}")',
                      [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])], data={"seller-guard": _ks(seller)})
    if not r1.get("ok"):
        return jsonify(r1)
    # Los gastos NO se pagan aquí: se quedan en la caja y los pagas por separado con "Pagar",
    # cada uno a su wallet y concepto (gestoría, notario, ITP…), en USDC o a tu wallet para €.
    m["comprado"] = True
    m["valor_actual"] = str(precio)     # entra en el fondo a su precio de compra; se revaloriza luego
    meta[rid] = m
    _save_json(LOCALES_PATH, meta)
    _log("comprar-local", {"id": rid, "precio": str(precio), "destino": seller, "rk": r1.get("rk")})
    dst = "el vendedor (USDC)" if destino and _pub_de(destino) else "tu wallet de gestor"
    return jsonify({"ok": True, "resumen": f"Local comprado: {precio} {KOB_NAME} pagados a {dst}. "
                    f"Los gastos ({gastos} {KOB_NAME}) siguen en la caja — págalos con 'Pagar' a cada concepto/proveedor."})

@app.route("/api/admin/locales")
def admin_locales():
    """Locales que ya son del fondo (comprados) con su valoración actual."""
    e = _need_admin()
    if e:
        return e
    meta = _load_json(LOCALES_PATH, {})
    out = []
    for rid, m in meta.items():
        if m.get("comprado"):
            out.append({"id": rid, "nombre": m.get("nombre", "") or rid,
                        "precio": _num(m.get("precio_local")) or 0,
                        "valor": _num(m.get("valor_actual")) or _num(m.get("precio_local")) or 0})
    total = sum(x["valor"] for x in out)
    return jsonify({"ok": True, "locales": out, "total": total})

@app.route("/api/admin/revalorizar", methods=["POST"])
def admin_revalorizar():
    """Fija el nuevo valor de UN local; el valor-inmuebles del fondo = suma de todos."""
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    rid = (d.get("id") or "").strip()
    try:
        valor = Decimal(str(d.get("valor")))
    except Exception:
        return jsonify({"ok": False, "error": "valor invalido"}), 400
    if valor < 0:
        return jsonify({"ok": False, "error": "valor >= 0"}), 400
    meta = _load_json(LOCALES_PATH, {})
    if rid not in meta or not meta[rid].get("comprado"):
        return jsonify({"ok": False, "error": "local no encontrado o no comprado"}), 400
    meta[rid]["valor_actual"] = str(valor)
    _save_json(LOCALES_PATH, meta)
    total = sum(Decimal(str(m.get("valor_actual") or m.get("precio_local") or 0))
                for m in meta.values() if m.get("comprado"))
    res = _send_server(f'({MOD}.set-valor-inmuebles {_pd(total)})', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        _log("tasar", {"local": rid, "valor": str(valor), "total": str(total), "rk": res.get("rk")})
    return jsonify({"ok": res.get("ok"), "total": str(total), "error": res.get("error")})

@app.route("/api/admin/comprar-inmueble", methods=["POST"])
def admin_comprar_inmueble():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    seller = (d.get("seller") or "").strip()
    if not seller:
        seller = _empresa_acct()       # vendedor simulado por defecto = la cuenta de empresa
    if not _pub_de(seller):
        return jsonify({"ok": False, "error": "vendedor k: invalido"}), 400
    try:
        amount = Decimal(str(d.get("amount")))
    except Exception:
        return jsonify({"ok": False, "error": "amount invalido"}), 400
    nota = (d.get("nota") or "").replace('"', "'")
    code = f'({MOD}.acquire-property "{seller}" {_pd(amount)} "{nota}")'
    res = _send_server(code, [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])], data={"seller-guard": _ks(seller)})
    if res.get("ok"):
        _log("comprar-inmueble", {"seller": seller, "amount": str(amount), "nota": nota})
    return jsonify(res)

@app.route("/api/admin/dividendo", methods=["POST"])
def admin_dividendo():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    try:
        total = Decimal(str(d.get("amount")))
    except Exception:
        return jsonify({"ok": False, "error": "amount invalido"}), 400
    if total <= 0:
        return jsonify({"ok": False, "error": "amount > 0"}), 400
    fund = _read(f"({MOD}.get-fund)") or {}
    caja = Decimal(str(_num(fund.get("caja")) or 0))
    supply = Decimal(str(_num(fund.get("supply")) or 0))
    if supply <= 0:
        return jsonify({"ok": False, "error": "no hay tokens en circulacion"}), 400
    if total > caja:
        return jsonify({"ok": False, "error": f"la caja solo tiene {caja} KOB"}), 400
    # reparto PRO-RATA: cada socio cobra segun su % (balance/supply), pagado desde la caja
    lst = _read(f"({MOD}.list-whitelist)") or []
    repartos = []
    q = Decimal("0.000001")
    for it in lst:
        a = it.get("account")
        b = Decimal(str(_num(_read(f'({MOD}.get-balance "{a}")')) or 0))
        if b <= 0:
            continue
        share = (b / supply * total).quantize(q, rounding=ROUND_DOWN)
        if share <= 0:
            continue
        res = _send_server(f'({MOD}.pay-expense "{a}" {_pd(share)} "dividendo")',
                           [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])], data={"payee": _ks(a)})
        repartos.append({"socio": a, "kob": str(share), "ok": res.get("ok")})
    _log("dividendo", {"total": str(total), "repartos": repartos})
    _mail("Dividendo repartido", f"Repartido dividendo entre {len(repartos)} socios ({total} {KOB_NAME}).")
    return jsonify({"ok": True, "repartos": repartos,
                    "resumen": f"{len(repartos)} socios, {sum(Decimal(r['kob']) for r in repartos)} {KOB_NAME} repartidos"})

@app.route("/api/admin/propuesta", methods=["POST"])
def admin_propuesta():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    pid = _valid_id(d.get("id"))
    if not pid:
        return jsonify({"ok": False, "error": "id de propuesta invalido"}), 400
    desc = (d.get("description") or "").replace('"', "'")
    opts = [str(o).replace('"', "'") for o in (d.get("options") or []) if str(o).strip()]
    dias = int(d.get("dias") or 7)
    if not (pid and desc and len(opts) >= 2):
        return jsonify({"ok": False, "error": "faltan datos (id, descripcion, >=2 opciones)"}), 400
    dl = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + dias * 86400))
    opts_pact = "[" + " ".join(f'"{o}"' for o in opts) + "]"
    code = f'({MOD}.create-proposal "{pid}" "{desc}" {opts_pact} (time "{dl}"))'
    res = _send_server(code, [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        ids = _load_json(PROP_PATH, [])
        if pid not in ids:
            ids.append(pid); _save_json(PROP_PATH, ids)
        _log("propuesta", {"id": pid, "opciones": opts})
    return jsonify(res)

@app.route("/api/admin/cerrar-propuesta", methods=["POST"])
def admin_cerrar():
    e = _need_admin()
    if e:
        return e
    pid = _valid_id((request.get_json(silent=True) or {}).get("id"))
    if not pid:
        return jsonify({"ok": False, "error": "id invalido"}), 400
    res = _send_server(f'({MOD}.close-proposal "{pid}")', [_cap(f"{MOD}.ADMIN", []), _cap("coin.GAS", [])])
    if res.get("ok"):
        _log("cerrar-propuesta", {"id": pid})
    return jsonify(res)

@app.route("/api/admin/redencion", methods=["POST"])
def admin_redencion():
    e = _need_admin()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    pub, _ = _deployer()
    gest = "k:" + pub
    caja = _read(f"({MOD}.caja-account)")
    try:
        val = Decimal(str(d.get("sale_value")))
    except Exception:
        return jsonify({"ok": False, "error": "sale_value invalido"}), 400
    code = f'({MOD}.open-redemption "{gest}" {_pd(val)})'
    clist = [_cap(f"{MOD}.ADMIN", []), _cap(f"{KOB}.TRANSFER", [gest, caja, {"decimal": str(val)}]), _cap("coin.GAS", [])]
    res = _send_server(code, clist)
    if res.get("ok"):
        _log("redencion", {"sale_value": str(val)})
    return jsonify(res)

# --------------------------------------------------------------------------
#  Visor de tx + PWA
# --------------------------------------------------------------------------
@app.route("/tx")
def ver_tx():
    rk = (request.args.get("rk") or "").strip()
    estado, datos, err = "pendiente", None, None
    if rk:
        try:
            ent = (requests.post(_base() + "/poll", json={"requestKeys": [rk]}, timeout=TIMEOUT).json() or {}).get(rk)
            if ent:
                res = ent.get("result") or {}
                if res.get("status") == "success":
                    estado, datos = "ok", res.get("data")
                else:
                    estado, err = "fallo", res.get("error")
        except Exception as e:
            err = str(e)
    html = ("<meta charset=utf-8><body style='font-family:system-ui;max-width:640px;margin:40px auto;padding:0 16px'>"
            f"<h2>Transaccion KL1</h2><p><b>requestKey:</b> {rk}</p><p><b>estado:</b> {estado}</p>"
            f"<pre style='background:#f4f4f5;padding:12px;border-radius:8px;white-space:pre-wrap'>"
            f"{json.dumps(datos or err, ensure_ascii=False, indent=2)}</pre>"
            "<a href='/'>&larr; Volver</a></body>")
    return Response(html, mimetype="text/html")

@app.route("/sw.js")
def sw():
    js = ("const V='kl1-" + PWA_VERSION + "';"
          "self.addEventListener('install',e=>self.skipWaiting());"
          "self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.map(x=>x!==V&&caches.delete(x))))));"
          "self.addEventListener('fetch',e=>{});")
    return Response(js, mimetype="application/javascript")

@app.route("/manifest.json")
def manifest():
    return jsonify({"name": FONDO_NOMBRE, "short_name": FONDO_SIMBOLO, "start_url": "/", "display": "standalone",
                    "background_color": "#0b1220", "theme_color": "#0b1220",
                    "icons": [{"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"}]})

@app.route("/icon.svg")
def icon():
    txt = (FONDO_SIMBOLO or "F")[:4]
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='20' fill='#0b1220'/>"
           f"<text x='50' y='62' font-size='34' font-family='system-ui' font-weight='700' fill='#5eead4' text-anchor='middle'>{txt}</text></svg>")
    return Response(svg, mimetype="image/svg+xml")

# Ruta secreta del panel admin (ADMIN_PATH viene del portal.json).
def _render(admin=False):
    html = (PAGE.replace("__VER__", PWA_VERSION).replace("__MOD__", MOD)
            .replace("__NET__", NETWORK).replace("__KOB__", KOB_NAME)
            .replace("__SIMBOLO__", FONDO_SIMBOLO).replace("__NOMBRE__", FONDO_NOMBRE)
            .replace("__ADMINEMAIL__", MASTER_EMAIL)
            .replace("__ADMIN__", "1" if admin else "0"))
    return Response(html, mimetype="text/html")

@app.route("/")
def index():
    return _render(admin=False)

# La plantilla del PORTAL DEL FONDO (parametrizada de KL1).
from portal_templates import PAGE  # noqa: E402

if ADMIN_PATH:
    app.add_url_rule("/" + ADMIN_PATH, "admin_secret", lambda: _render(admin=True))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("FORJA_PORTAL_PORT", "8092")), debug=False)
