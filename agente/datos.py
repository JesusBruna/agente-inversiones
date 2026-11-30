"""Fuentes de datos gratuitas: DolarAPI, ArgentinaDatos, data912, Yahoo Finance, CoinGecko."""
import datetime as dt
import math

from .http import get_json

D912 = "https://data912.com/live/"
ADATOS = "https://api.argentinadatos.com/v1/"


def dolares():
    out = {}
    for d in get_json("https://dolarapi.com/v1/dolares"):
        out[d["casa"]] = {"compra": d["compra"], "venta": d["venta"], "fecha": d["fechaActualizacion"]}
    return out


def riesgo_pais(dias=30):
    serie = get_json(ADATOS + "finanzas/indices/riesgo-pais")
    serie = serie[-dias:]
    return {"ultimo": serie[-1], "hace_7": serie[-6] if len(serie) > 6 else None, "hace_30": serie[0]}


def inflacion(meses=6):
    return get_json(ADATOS + "finanzas/indices/inflacion")[-meses:]


def plazo_fijo_tna():
    datos = get_json(ADATOS + "finanzas/tasas/plazoFijo")
    tasas = [d["tnaClientes"] for d in datos if d.get("tnaClientes")]
    return {"tna_promedio": sum(tasas) / len(tasas) if tasas else None,
            "tna_max": max(tasas) if tasas else None}


def data912(panel):
    """Paneles: arg_stocks, arg_cedears, arg_bonds, arg_corp, arg_notes."""
    return {d["symbol"]: d for d in get_json(D912 + panel)}


def fci(categoria, fecha=None):
    url = ADATOS + f"finanzas/fci/{categoria}/" + (fecha.strftime("%Y/%m/%d") if fecha else "ultimo")
    return {d["fondo"]: d for d in get_json(url)}


def fci_rendimiento(categoria, fondo, dias=30):
    """Rendimiento del FCI en los últimos `dias` según valor de cuotaparte."""
    hoy = fci(categoria).get(fondo)
    if not hoy:
        return None
    fecha_hoy = dt.date.fromisoformat(hoy["fecha"])
    for extra in range(0, 6):  # buscar día hábil hacia atrás
        f = fecha_hoy - dt.timedelta(days=dias + extra)
        try:
            ant = fci(categoria, f).get(fondo)
        except Exception:  # noqa: BLE001
            ant = None
        if ant and ant.get("vcp"):
            r = hoy["vcp"] / ant["vcp"] - 1
            return {"vcp": hoy["vcp"], "fecha": hoy["fecha"], "rend_periodo": r,
                    "dias": (fecha_hoy - f).days, "tea_aprox": (1 + r) ** (365 / (fecha_hoy - f).days) - 1}
    return {"vcp": hoy["vcp"], "fecha": hoy["fecha"]}


def yahoo_historia(simbolo, rango="1y"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{simbolo}?range={rango}&interval=1d"
    r = get_json(url)["chart"]["result"][0]
    cierres = [c for c in r["indicators"]["quote"][0]["close"] if c is not None]
    return {"meta": r["meta"], "cierres": cierres}


def _rsi(c, n=14):
    if len(c) <= n:
        return None
    gan = per = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        gan += max(d, 0)
        per += max(-d, 0)
    gan /= n
    per /= n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        gan = (gan * (n - 1) + max(d, 0)) / n
        per = (per * (n - 1) + max(-d, 0)) / n
    return 100.0 if per == 0 else 100 - 100 / (1 + gan / per)


def tecnico(simbolo):
    """Indicadores técnicos básicos a partir de 1 año de cierres diarios."""
    h = yahoo_historia(simbolo)
    c = h["cierres"]
    if len(c) < 30:
        return None
    ult = h["meta"].get("regularMarketPrice") or c[-1]

    def var(n):
        return ult / c[-n - 1] - 1 if len(c) > n else None

    rets = [math.log(c[i] / c[i - 1]) for i in range(max(1, len(c) - 30), len(c))]
    media = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - media) ** 2 for x in rets) / (len(rets) - 1)) * math.sqrt(252)
    maximo, minimo = max(c), min(c)
    sma50 = sum(c[-50:]) / min(50, len(c))
    sma200 = sum(c[-200:]) / min(200, len(c))
    return {
        "simbolo": simbolo, "precio": round(ult, 4), "moneda": h["meta"].get("currency"),
        "var_1d": var(1), "var_5d": var(5), "var_1m": var(21), "var_3m": var(63), "var_1a": ult / c[0] - 1,
        "max_52s": maximo, "min_52s": minimo, "dist_max": ult / maximo - 1,
        "sma50": sma50, "sma200": sma200, "sobre_sma200": ult > sma200,
        "rsi14": _rsi(c), "vol_30d_anual": vol,
    }


def cripto():
    return get_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum"
                    "&vs_currencies=usd&include_24hr_change=true")
