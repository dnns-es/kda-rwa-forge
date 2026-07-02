# -*- coding: utf-8 -*-
"""
Forja DNNS — motor del asistente "Blockchain" (lanzar un proyecto tokenizado).

Orquesta los pasos, sin UI (la UI del portal los llamará en orden):
  1) generar la cuenta deployer (la que gobierna el contrato y paga gas).
  2) guardar el dossier de claves CIFRADO con la contraseña del operador.
  3) mostrar la dirección y ESPERAR a que le llegue KDA (poll de saldo).
  4) desplegar el token nativo + contrato del fondo (firma el deployer descifrado).

Seguridad: la clave privada solo existe en claro EN MEMORIA durante el paso 4; en disco
va siempre cifrada (`dossier.enc`). La contraseña no se guarda.
"""
import os, json, time
import cripto, kadena, plantilla

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def paso1_generar_deployer():
    """Devuelve la cuenta deployer nueva (account/public/secret). Enseñar el 'secret'
       UNA vez al operador; no se persiste sin cifrar."""
    return cripto.generar_cuenta()


def paso2_guardar_dossier(cfg, deployer, passphrase, extra=None, ruta=None):
    """Cifra el dossier (deployer + metadatos del proyecto) y lo escribe en disco."""
    ruta = ruta or os.path.join(BASE_DIR, f'dossier-{cfg["id"]}.enc')
    dossier = {
        "proyecto": {k: cfg.get(k) for k in ("id", "nombre", "red", "namespace", "modulo", "simbolo")},
        "deployer": deployer,
        "admin_keyset": plantilla.admin_keyset(cfg),
        "creado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if extra:
        dossier.update(extra)
    sobre = cripto.cifrar(dossier, passphrase, perfil=cfg.get("cifrado", "moderate"))
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(sobre, f)
    return ruta


def abrir_dossier(ruta, passphrase):
    """Descifra el dossier (necesita la contraseña correcta)."""
    return cripto.descifrar(json.load(open(ruta, encoding="utf-8")), passphrase)


def paso3_estado_fondeo(cfg, cuenta, minimo):
    """Consulta puntual: ¿tiene la cuenta al menos 'minimo' KDA para desplegar?"""
    saldo = kadena.saldo_kda(cfg, cuenta)
    return {"saldo": saldo, "minimo": minimo, "fondeada": saldo >= minimo, "cuenta": cuenta}


def paso3_esperar_fondeo(cfg, cuenta, minimo, timeout=600, intervalo=10, on_tick=None):
    """Bloquea hasta que la cuenta llegue a 'minimo' KDA o se agote 'timeout'."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        est = paso3_estado_fondeo(cfg, cuenta, minimo)
        if on_tick:
            on_tick(est)
        if est["fondeada"]:
            return est
        time.sleep(intervalo)
    return paso3_estado_fondeo(cfg, cuenta, minimo)


def paso_grifo(cfg, passphrase, ruta_dossier=None, amount=100.0):
    """Pide KDA al grifo de testnet para el deployer del proyecto (firma el deployer,
    descifrado en memoria con la passphrase). Solo testnet06."""
    ruta_dossier = ruta_dossier or os.path.join(BASE_DIR, f'dossier-{cfg["id"]}.enc')
    dep = abrir_dossier(ruta_dossier, passphrase)["deployer"]
    return kadena.pedir_grifo(cfg, dep["public"], dep["secret"], amount)


def paso4_desplegar(cfg, passphrase, ruta_dossier=None, gas=150000, enviar=False):
    """Renderiza el contrato desde la config y lo despliega firmando con el deployer.
       enviar=False (por defecto): construye y FIRMA la tx pero NO la difunde (dry-run
       seguro, no gasta gas). enviar=True: la difunde y espera el resultado."""
    ruta_dossier = ruta_dossier or os.path.join(BASE_DIR, f'dossier-{cfg["id"]}.enc')
    dossier = abrir_dossier(ruta_dossier, passphrase)          # clave en claro solo aquí, en memoria
    dep = dossier["deployer"]

    code = plantilla.render(cfg)                               # contrato del fondo, ya parametrizado
    data = {"admin": {"keys": [dep["public"]], "pred": "keys-all"}}   # keyset del admin del contrato
    signed, rk = kadena.firmar_tx(cfg, code, dep["secret"], dep["public"],
                                  data=data, clist=None, gas=gas)     # sin acotar: deploy/governance

    if not enviar:
        return {"ok": True, "enviado": False, "rk": rk, "lineas": len(code.splitlines()),
                "modulo": f'{cfg["namespace"]}.{cfg["modulo"]}',
                "nota": "dry-run: tx firmada y validada, NO difundida (no gasta gas)"}
    rk_real = kadena.enviar(cfg, signed)
    res = kadena.esperar(cfg, rk_real)
    res["enviado"] = True
    return res


if __name__ == "__main__":
    # Autotest OFFLINE del motor (no despliega nada; el paso4 va en dry-run).
    cfg = json.load(open(os.path.join(BASE_DIR, "proyecto.json"), encoding="utf-8"))
    cfg["chain"] = cfg.get("chain", "2")
    PASS = "Prueba-Passphrase-123"
    import tempfile
    ruta = os.path.join(tempfile.gettempdir(), "forja-dossier-test.enc")

    print("paso1: generar deployer")
    dep = paso1_generar_deployer()
    print("  cuenta:", dep["account"])

    print("paso2: guardar dossier cifrado")
    paso2_guardar_dossier(cfg, dep, PASS, ruta=ruta)
    abierto = abrir_dossier(ruta, PASS)
    assert abierto["deployer"]["account"] == dep["account"]
    assert abierto["admin_keyset"] == f'{cfg["namespace"]}.{cfg["modulo"]}-admin'
    print("  dossier reabierto ok; admin keyset:", abierto["admin_keyset"])

    print("paso3: estado de fondeo (cuenta nueva -> 0 KDA)")
    est = paso3_estado_fondeo(cfg, dep["account"], minimo=1.0)
    print("  saldo:", est["saldo"], "fondeada:", est["fondeada"])
    assert est["fondeada"] is False

    print("paso4: desplegar en DRY-RUN (firma sin difundir)")
    r = paso4_desplegar(cfg, PASS, ruta_dossier=ruta, enviar=False)
    assert r["ok"] and r["enviado"] is False and r["lineas"] > 100
    print("  modulo:", r["modulo"], "| lineas:", r["lineas"], "| rk:", r["rk"][:16] + "…")

    os.remove(ruta)
    print("\nTODO OK (motor listo; despliegue real = enviar=True, gasta gas)")
