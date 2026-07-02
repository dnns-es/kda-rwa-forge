# -*- coding: utf-8 -*-
"""
Forja DNNS — cliente del nodo Kadena (fork comunitario / testnet / mainnet).

Lo mínimo para el asistente: leer (local), consultar saldo, firmar una tx con la
clave del deployer, enviarla (send) y esperar el resultado (poll). Sin estado global:
todo recibe la config del proyecto (red, nodo, chain).

Firma reutilizando `cripto.firmar_hex` (Ed25519). El "hash" de la tx de Kadena es el
blake2b-256 del comando serializado, en base64url sin '='.
"""
import json, time, base64, hashlib
import requests
import cripto

GAS_PRICE = 0.0000001
TIMEOUT   = 25


def base_url(cfg):
    nodo = cfg["nodo"].rstrip("/")
    return f'{nodo}/chainweb/0.0/{cfg["red"]}/chain/{cfg["chain"]}/pact/api/v1'


def _num(v):
    """Importe Pact ({'decimal':..}/{'int':..}/num) -> float, o None."""
    if isinstance(v, dict):
        v = v.get("decimal", v.get("int"))
    try:
        return float(v)
    except Exception:
        return None


def _hash_cmd(cmd_str):
    dig = hashlib.blake2b(cmd_str.encode(), digest_size=32).digest()
    return dig, base64.urlsafe_b64encode(dig).decode().rstrip("=")


def local(cfg, code, data=None):
    """Lectura pura (sin gas, sin firma). Devuelve el objeto 'result' del nodo."""
    cmd = {"networkId": cfg["red"], "payload": {"exec": {"code": code, "data": data or {}}},
           "signers": [], "meta": {"chainId": cfg["chain"], "sender": "", "gasLimit": 150000,
           "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "forja-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    _, h = _hash_cmd(s)
    r = requests.post(base_url(cfg) + "/local?signatureVerification=false&preflight=false",
                      json={"cmd": s, "hash": h, "sigs": []}, timeout=TIMEOUT)
    r.raise_for_status()
    return (r.json() or {}).get("result") or {}


def leer(cfg, code, data=None):
    """Como local() pero devuelve solo los datos si fue success, o None."""
    res = local(cfg, code, data)
    return res.get("data") if res.get("status") == "success" else None


def saldo_kda(cfg, cuenta):
    """Saldo de KDA (gas) de una cuenta. 0.0 si la cuenta no existe todavia."""
    v = _num(leer(cfg, f'(coin.get-balance "{cuenta}")'))
    return v if v is not None else 0.0


def firmar_tx(cfg, code, secret_hex, pub_hex, data=None, clist=None, gas=150000):
    """Construye y FIRMA una tx exec con la clave dada. Devuelve (signed, rk).
       clist=None -> firma SIN acotar (necesario para deploy/governance)."""
    signer = {"pubKey": pub_hex}
    if clist is not None:
        signer["clist"] = clist
    cmd = {"networkId": cfg["red"], "payload": {"exec": {"code": code, "data": data or {}}},
           "signers": [signer], "meta": {"chainId": cfg["chain"], "sender": "k:" + pub_hex,
           "gasLimit": gas, "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "forja-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    dig, rk = _hash_cmd(s)
    sig = cripto.firmar_hex(secret_hex, dig)
    return {"cmd": s, "hash": rk, "sigs": [{"sig": sig}]}, rk


FAUCET = "c:qMjAt3qVzls1RV3Ecbfs_H41UsOo-6Lj1jUjyuadxSo"   # faucet.coin-faucet-v1.FAUCET_ACCOUNT (testnet06)


def pedir_grifo(cfg, pub_hex, secret_hex, amount=100.0):
    """Pide KDA al grifo de testnet06 para la cuenta del deployer. La firma la pone el
    RECEPTOR (el deployer); el grifo paga su propio gas. Máx 100/petición, cooldown 30 min."""
    if cfg.get("red") != "testnet06":
        raise RuntimeError("el grifo solo existe en testnet06 (en mainnet no hay grifo)")
    acct = "k:" + pub_hex
    # El grifo se vacía por chain: pedir como mucho lo disponible (deja margen para su gas).
    disponible = saldo_kda(cfg, FAUCET)
    if disponible < 0.15:
        raise RuntimeError(f"el grifo no tiene fondos en chain {cfg['chain']} ({disponible} KDA)")
    amount = min(float(amount), 100.0, disponible - 0.1)   # deja margen para el gas del grifo
    existe = leer(cfg, f'(coin.get-balance "{acct}")') is not None
    amt = f"{amount:.4f}"
    if existe:
        code = f'(faucet.coin-faucet-v1.request-coin "{acct}" {amt})'
        data = {"tx-type": "exec", "exec-code": [code]}
    else:
        code = f'(faucet.coin-faucet-v1.create-and-request-coin "{acct}" (read-keyset "ks") {amt})'
        data = {"ks": {"keys": [pub_hex], "pred": "keys-all"}, "tx-type": "exec", "exec-code": [code]}
    gas = 2000
    signer = {"pubKey": pub_hex, "clist": [
        {"name": "faucet.coin-faucet-v1.GAS_PAYER", "args": [FAUCET, gas, {"decimal": str(GAS_PRICE)}]},
        {"name": "coin.TRANSFER", "args": [FAUCET, acct, {"decimal": amt}]},
    ]}
    cmd = {"networkId": cfg["red"], "payload": {"exec": {"code": code, "data": data}},
           "signers": [signer], "meta": {"chainId": cfg["chain"], "sender": FAUCET, "gasLimit": gas,
           "gasPrice": GAS_PRICE, "ttl": 600, "creationTime": int(time.time())},
           "nonce": "faucet-" + str(int(time.time() * 1000))}
    s = json.dumps(cmd, separators=(",", ":"))
    dig, rk = _hash_cmd(s)
    signed = {"cmd": s, "hash": rk, "sigs": [{"sig": cripto.firmar_hex(secret_hex, dig)}]}
    enviar(cfg, signed)
    res = esperar(cfg, rk)
    res["amount"] = amt
    return res


def enviar(cfg, signed):
    """Envia una tx firmada. Devuelve el requestKey o lanza excepcion con el motivo."""
    r = requests.post(base_url(cfg) + "/send", json={"cmds": [signed]}, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise RuntimeError("el nodo rechazo la tx: " + r.text[:200])
    return (r.json().get("requestKeys") or [signed["hash"]])[0]


def esperar(cfg, rk, intentos=30, intervalo=2):
    """Espera el resultado de una tx. Devuelve {ok, rk, data|error|pendiente}."""
    for _ in range(intentos):
        time.sleep(intervalo)
        try:
            ent = (requests.post(base_url(cfg) + "/poll", json={"requestKeys": [rk]},
                                 timeout=TIMEOUT).json() or {}).get(rk)
        except Exception:
            continue
        if ent:
            res = ent.get("result") or {}
            if res.get("status") == "success":
                return {"ok": True, "rk": rk, "data": res.get("data")}
            return {"ok": False, "rk": rk, "error": res.get("error")}
    return {"ok": True, "rk": rk, "pendiente": True}


if __name__ == "__main__":
    # Verificacion de solo-lectura contra el nodo (no gasta gas): saldo de una cuenta.
    import sys
    cfg = json.load(open("proyecto.json", encoding="utf-8"))
    cuenta = sys.argv[1] if len(sys.argv) > 1 else "k:be0f5ef219c6585043d3dbb0ad1bb128059d6ee0e5631441c57d31bedd3f4e1c"
    print("nodo:", base_url(cfg))
    print(f"saldo KDA de {cuenta[:16]}…:", saldo_kda(cfg, cuenta), "KDA")
