# -*- coding: utf-8 -*-
"""
Forja DNNS — nucleo criptografico de la lanzadera de proyectos tokenizados.

Dos cosas, y solo dos, para que sean auditables por separado:
  1) generar el par de claves de una cuenta Kadena (Ed25519).
  2) cifrar / descifrar el "dossier" de claves con una CONTRASENA que aporta el humano.

Principio de seguridad (decidido con Antonio, 2026-07-02):
  - La clave privada se genera en el servidor pero se ENTREGA una vez y se guarda SOLO CIFRADA.
  - La contrasena de cifrado NO se persiste en ningun sitio: sin ella, el dossier es ilegible
    (ni el propio servidor puede abrirlo). Asi un robo del disco -o del CT- no expone las claves.
  - KDF Argon2id (memory-hard, resistente a fuerza bruta por GPU/ASIC) + XSalsa20-Poly1305
    (cifrado autenticado: si tocan el ciphertext, falla al descifrar).

Depende solo de PyNaCl (ya es dependencia de los portales DNNS).
"""
import json, base64
from nacl import pwhash, secret, utils
from nacl.signing import SigningKey

VERSION = 1

# Coste del KDF. MODERATE ~ cientos de MB y <1s (equilibrio sano en un CT).
# SENSITIVE ~ 1 GB y varios segundos (maxima dureza; solo si el CT tiene RAM de sobra).
_PERFILES = {
    "moderate":  (pwhash.argon2id.OPSLIMIT_MODERATE,  pwhash.argon2id.MEMLIMIT_MODERATE),
    "sensitive": (pwhash.argon2id.OPSLIMIT_SENSITIVE, pwhash.argon2id.MEMLIMIT_SENSITIVE),
}


# --------------------------------------------------------------------------
#  1) Claves de cuenta Kadena
# --------------------------------------------------------------------------
def generar_cuenta():
    """Genera una cuenta Kadena nueva. Devuelve dict con:
       account ('k:'+public), public (hex), secret (hex, 32 bytes seed).
       El 'secret' es lo que hay que proteger; el 'account'/'public' son publicos."""
    sk = SigningKey.generate()
    public = sk.verify_key.encode().hex()
    secret_hex = sk.encode().hex()
    return {"account": "k:" + public, "public": public, "secret": secret_hex}


def firmar_hex(secret_hex, mensaje_bytes):
    """Firma bytes con la clave privada (para deploy/tx). Devuelve la firma en hex.
       Coincide con el patron de los portales: SigningKey(bytes.fromhex(sec)).sign(...)."""
    return SigningKey(bytes.fromhex(secret_hex)).sign(mensaje_bytes).signature.hex()


# --------------------------------------------------------------------------
#  2) Cifrado del dossier con contrasena
# --------------------------------------------------------------------------
def cifrar(obj, passphrase, perfil="moderate"):
    """Cifra un objeto JSON-serializable con una contrasena. Devuelve un SOBRE (dict)
       que se puede guardar tal cual en disco: no contiene la contrasena, solo la sal,
       los parametros del KDF y el texto cifrado autenticado."""
    if not passphrase:
        raise ValueError("hace falta una contrasena de cifrado")
    ops, mem = _PERFILES[perfil]
    salt = utils.random(pwhash.argon2id.SALTBYTES)
    key = pwhash.argon2id.kdf(secret.SecretBox.KEY_SIZE, passphrase.encode("utf-8"),
                              salt, opslimit=ops, memlimit=mem)
    box = secret.SecretBox(key)
    plano = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    cifrado = box.encrypt(plano)          # incluye el nonce delante del ciphertext
    return {
        "v": VERSION, "kdf": "argon2id", "perfil": perfil,
        "ops": ops, "mem": mem,
        "salt": base64.b64encode(salt).decode(),
        "ct": base64.b64encode(cifrado).decode(),
    }


def descifrar(sobre, passphrase):
    """Abre un sobre creado por cifrar(). Lanza excepcion si la contrasena es incorrecta
       o si el sobre fue manipulado (cifrado autenticado)."""
    salt = base64.b64decode(sobre["salt"])
    key = pwhash.argon2id.kdf(secret.SecretBox.KEY_SIZE, passphrase.encode("utf-8"),
                              salt, opslimit=sobre["ops"], memlimit=sobre["mem"])
    box = secret.SecretBox(key)
    plano = box.decrypt(base64.b64decode(sobre["ct"]))
    return json.loads(plano.decode("utf-8"))


# --------------------------------------------------------------------------
#  Autotest (se ejecuta con: python cripto.py)
# --------------------------------------------------------------------------
if __name__ == "__main__":
    print("== generar cuenta ==")
    c = generar_cuenta()
    assert c["account"].startswith("k:") and len(c["public"]) == 64 and len(c["secret"]) == 64
    print("account:", c["account"])

    print("== firmar ==")
    firma = firmar_hex(c["secret"], b"hola forja")
    assert len(firma) == 128
    print("firma ok (128 hex)")

    print("== cifrar / descifrar (contrasena correcta) ==")
    dossier = {"proyecto": "demo", "deployer": c, "creado": "2026-07-02"}
    sobre = cifrar(dossier, "Contrasena-Fuerte-123", perfil="moderate")
    assert "secret" not in json.dumps(sobre)          # el sobre NO filtra la clave
    abierto = descifrar(sobre, "Contrasena-Fuerte-123")
    assert abierto == dossier
    print("descifrado ok; el sobre no contiene la clave en claro")

    print("== contrasena incorrecta debe fallar ==")
    try:
        descifrar(sobre, "otra-clave")
        raise SystemExit("FALLO: descifro con clave mala")
    except Exception as e:
        print("rechazada clave mala:", type(e).__name__)

    print("== manipular el ciphertext debe fallar ==")
    malo = dict(sobre); raw = bytearray(base64.b64decode(malo["ct"])); raw[-1] ^= 1
    malo["ct"] = base64.b64encode(bytes(raw)).decode()
    try:
        descifrar(malo, "Contrasena-Fuerte-123")
        raise SystemExit("FALLO: descifro un sobre manipulado")
    except Exception as e:
        print("rechazado sobre manipulado:", type(e).__name__)

    print("\nTODO OK")
