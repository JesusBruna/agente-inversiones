"""Noticias vía RSS de Google News (gratis, sin clave)."""
import email.utils
import urllib.parse
import xml.etree.ElementTree as ET

from .http import get


def buscar(consulta, max_items=6, idioma="es-419", pais="AR", dias=3):
    q = urllib.parse.quote(f"{consulta} when:{dias}d")
    url = f"https://news.google.com/rss/search?q={q}&hl={idioma}&gl={pais}&ceid={pais}:{idioma}"
    raiz = ET.fromstring(get(url))
    items = []
    for it in raiz.iter("item"):
        fecha = it.findtext("pubDate")
        try:
            fecha = email.utils.parsedate_to_datetime(fecha).isoformat()
        except Exception:  # noqa: BLE001
            pass
        items.append({"titulo": it.findtext("title"), "fuente": it.findtext("source"),
                      "fecha": fecha, "link": it.findtext("link")})
        if len(items) >= max_items:
            break
    return items
