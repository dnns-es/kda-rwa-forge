# -*- coding: utf-8 -*-
"""
Forja DNNS — renderizador de la plantilla del contrato del fondo.

Coge `proyecto.json` (la config) + `plantilla_fondo.pact` (el contrato con marcadores
{{...}}) y produce el `.pact` listo para desplegar. Sin dependencias externas.

Marcadores de la plantilla:
  {{NS}}      namespace           (config: namespace)   p.ej. free  |  n_<hash>
  {{MOD}}     nombre del modulo   (config: modulo)      p.ej. demofund
  {{STABLE}}  token estable caja  (config: stable)      p.ej. free.kob
  {{PREC}}    decimales del token (config: decimales)   p.ej. 6
  {{SYM}}     etiqueta/simbolo    (config: simbolo)     p.ej. DEMO
El keyset admin NO es un marcador aparte: se deriva como  {{NS}}.{{MOD}}-admin.
"""
import os, re, json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(BASE_DIR, "plantilla_fondo.pact")

# config -> marcador
_MAPA = {"namespace": "NS", "modulo": "MOD", "stable": "STABLE",
         "decimales": "PREC", "simbolo": "SYM"}
_RE_MODULO = re.compile(r"^[a-z][a-z0-9_-]{1,30}$")
_RE_NS     = re.compile(r"^[a-z][a-z0-9_-]{1,63}$")           # free | n_<hash>
_RE_STABLE = re.compile(r"^[a-z][a-z0-9_.-]{2,80}$")          # modulo.token


def _valida(cfg):
    faltan = [k for k in _MAPA if cfg.get(k) in (None, "")]
    if faltan:
        raise ValueError("faltan campos en la config: " + ", ".join(faltan))
    if not _RE_NS.match(str(cfg["namespace"])):
        raise ValueError("namespace invalido: " + str(cfg["namespace"]))
    if not _RE_MODULO.match(str(cfg["modulo"])):
        raise ValueError("modulo invalido (minusculas, empieza por letra): " + str(cfg["modulo"]))
    if not _RE_STABLE.match(str(cfg["stable"])):
        raise ValueError("stable invalido: " + str(cfg["stable"]))
    if int(cfg["decimales"]) < 0 or int(cfg["decimales"]) > 18:
        raise ValueError("decimales fuera de rango (0-18)")
    if cfg["namespace"] == "free" and cfg.get("red") == "mainnet01":
        raise ValueError("en mainnet NO se puede usar el namespace 'free' (colisiones): usa n_<hash>")


def render(cfg, plantilla_path=PLANTILLA):
    """Devuelve el codigo Pact del contrato del fondo listo para desplegar."""
    _valida(cfg)
    txt = open(plantilla_path, encoding="utf-8").read()
    for campo, marc in _MAPA.items():
        txt = txt.replace("{{" + marc + "}}", str(cfg[campo]))
    sobrantes = re.findall(r"\{\{[^}]+\}\}", txt)
    if sobrantes:
        raise ValueError("marcadores sin sustituir: " + ", ".join(sorted(set(sobrantes))))
    return txt


def admin_keyset(cfg):
    """Nombre del keyset admin derivado de la config."""
    return f'{cfg["namespace"]}.{cfg["modulo"]}-admin'


if __name__ == "__main__":
    import sys
    cfg = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE_DIR, "proyecto.json"),
                         encoding="utf-8"))
    code = render(cfg)
    destino = os.path.join(BASE_DIR, f'{cfg["modulo"]}.pact')
    open(destino, "w", encoding="utf-8").write(code)
    print(f'OK · {len(code.splitlines())} lineas · keyset admin: {admin_keyset(cfg)}')
    print(f'escrito: {destino}')
