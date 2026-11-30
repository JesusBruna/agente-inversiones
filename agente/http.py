"""Descargas HTTP con reintentos, solo librería estándar."""
import json
import time
import urllib.request

UA = "Mozilla/5.0 (agente-inversiones)"


def get(url, timeout=30, reintentos=3):
    ultimo = None
    for i in range(reintentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(2 ** i)
    raise RuntimeError(f"Fallo al descargar {url}: {ultimo}")


def get_json(url, **kw):
    return json.loads(get(url, **kw))
