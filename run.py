"""Recolecta datos y arma el contexto que Claude usa para escribir cada informe.

Uso: python3 run.py --modo apertura|cierre|semanal|mensual
Salida: salida/contexto_<modo>.json  (+ historial/valor_cartera.csv en cierre)
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import traceback

from agente import datos, noticias
from agente.universo import (ADRS_AR, CEDEARS_CALIDAD, EMISORES_ON, MACRO, NOTICIAS_MACRO,
                             SOBERANOS_USD, YAHOO_A_CEDEAR)

RAIZ = pathlib.Path(__file__).parent
ERRORES = []


def seguro(nombre, fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception as e:  # noqa: BLE001
        ERRORES.append(f"{nombre}: {e}")
        traceback.print_exc()
        return None


def en_paralelo(fn, claves, hilos=8):
    with cf.ThreadPoolExecutor(hilos) as ex:
        res = dict(zip(claves, ex.map(lambda k: seguro(str(k), fn, k), claves)))
    return {k: v for k, v in res.items() if v is not None}


def precio(panel, sym):
    d = panel.get(sym) if panel else None
    if not d:
        return None, None
    p = d.get("c") or d.get("px_bid") or d.get("px_ask")
    return p, d.get("pct_change")


def precio_respaldo(p, ccl):
    """Si BYMA no tiene precio en pesos (ej. antes de la apertura), estimarlo con el precio en USD x CCL / ratio."""
    if not (p.get("yahoo") and p.get("ratio") and ccl):
        return None
    usd = datos.yahoo_historia(p["yahoo"], "5d")["meta"]["regularMarketPrice"]
    return usd * ccl / p["ratio"]


def valuar_cartera(cartera, mep, paneles, ccl=None):
    filas = []
    for p in cartera["posiciones"]:
        f = {"ticker": p["ticker"], "nombre": p["nombre"], "bloque": p["bloque"], "tipo": p["tipo"]}
        try:
            if p["tipo"] in ("cedear", "accion_ar"):
                panel = paneles["arg_cedears"] if p["tipo"] == "cedear" else paneles["arg_stocks"]
                px, var = precio(panel, p["ticker"])
                if not px:
                    px = seguro(f"respaldo {p['ticker']}", precio_respaldo, p, ccl)
                    var = None
                    f["precio_estimado"] = True
                f.update(precio_ars=px, var_dia=var / 100 if var is not None else None,
                         valor_ars=px * p["cantidad"] if px else None)
            elif p["tipo"] == "bono":
                px, var = precio(paneles["arg_bonds"], p["ticker"])
                pxd, _ = precio(paneles["arg_bonds"], p.get("simbolo_usd"))
                if not px and pxd:
                    px = pxd * mep
                    f["precio_estimado"] = True
                f.update(precio_ars_x100=px, precio_usd_x100=pxd, var_dia=var / 100 if var is not None else None,
                         valor_ars=px * p["cantidad"] / 100 if px else None)
            elif p["tipo"] == "fci":
                info = datos.fci_rendimiento(p["fci"]["categoria"], p["fci"]["fondo"], dias=30)
                vcp = info["vcp"] / 1000
                valor = vcp * p["cantidad"] * (mep if p["fci"]["moneda"] == "USD" else 1)
                f.update(vcp=info["vcp"], fecha_vcp=info["fecha"], rend_30d=info.get("rend_periodo"),
                         tea_aprox=info.get("tea_aprox"), moneda_fci=p["fci"]["moneda"], valor_ars=valor)
            elif p["tipo"] == "efectivo_usd":
                f.update(valor_ars=p.get("cantidad_usd", 0) * mep, nota=p.get("nota"))
            elif p["tipo"] == "manual":
                f.update(valor_ars=p["valor_ars"], nota="valor manual: actualizar desde la app de Cocos")
        except Exception as e:  # noqa: BLE001
            ERRORES.append(f"valuar {p['ticker']}: {e}")
        if not f.get("valor_ars") and p["tipo"] != "efectivo_usd":
            ERRORES.append(f"sin precio para {p['ticker']}: el total de la cartera queda subestimado")
        filas.append(f)
    reserva = [f for f, p in zip(filas, cartera["posiciones"]) if p.get("excluir")]
    filas = [f for f, p in zip(filas, cartera["posiciones"]) if not p.get("excluir")]
    total = sum(f.get("valor_ars") or 0 for f in filas)
    for f in filas:
        v = f.get("valor_ars") or 0
        f["peso"] = v / total if total else 0
        f["valor_usd"] = v / mep
    bloques = {}
    for f in filas:
        bloques[f["bloque"]] = bloques.get(f["bloque"], 0) + f["peso"]
    desvios = {}
    for b, (mn, mx) in cartera["modelo_objetivo"].items():
        w = bloques.get(b, 0)
        estado = "ok" if mn <= w <= mx else ("bajo" if w < mn else "alto")
        desvios[b] = {"actual": w, "min": mn, "max": mx, "estado": estado}
    var_dia_total = sum((f.get("var_dia") or 0) * f["peso"] for f in filas)
    return {"total_ars": total, "total_usd": total / mep, "mep": mep, "var_dia_estimada": var_dia_total,
            "nota": "Total = plata invertible. La reserva (COCORMA, sueldo) NO se cuenta ni se analiza.",
            "reserva_excluida_ars": sum(f.get("valor_ars") or 0 for f in reserva),
            "aporte_mensual_ars": cartera.get("aporte_mensual_ars"),
            "posiciones": sorted(filas, key=lambda x: -x["peso"]), "bloques": bloques, "vs_modelo": desvios}


def alertas(cart, tec, reglas):
    out = []
    for f in cart["posiciones"]:
        if f["ticker"] == "YPFD" and f["peso"] > reglas.get("max_ypf", 1):
            out.append(f"YPF pesa {f['peso']:.1%} (> {reglas['max_ypf']:.0%}): no comprar más")
        elif f["peso"] > reglas["max_posicion_individual"] and f["tipo"] not in ("fci", "efectivo_usd") and f["bloque"] != "cedear_etf":
            out.append(f"{f['ticker']} pesa {f['peso']:.1%} (> {reglas['max_posicion_individual']:.0%} máximo sugerido)")
        if f.get("var_dia") is not None and f["var_dia"] <= reglas["alerta_caida_diaria"]:
            out.append(f"{f['ticker']} cae {f['var_dia']:.1%} en el día")
    for sym, t in tec.items():
        if t.get("dist_max") is not None and t["dist_max"] <= reglas["alerta_caida_desde_maximo"]:
            out.append(f"{sym} está {t['dist_max']:.0%} debajo de su máximo de 52 semanas")
        if t.get("rsi14") and t["rsi14"] < 30:
            out.append(f"{sym} en sobreventa (RSI {t['rsi14']:.0f})")
        if t.get("rsi14") and t["rsi14"] > 75:
            out.append(f"{sym} en sobrecompra (RSI {t['rsi14']:.0f})")
    for b, d in cart["vs_modelo"].items():
        if d["estado"] != "ok":
            out.append(f"Bloque {b}: {d['actual']:.1%} ({d['estado']} vs rango {d['min']:.0%}-{d['max']:.0%})")
    return out


def screening_ons(corp):
    """ONs en USD MEP (especie terminada en D) de emisores de calidad, con algo de volumen."""
    out = []
    for sym, d in corp.items():
        if not sym.endswith("D"):
            continue
        emisor = next((e for e, prefs in EMISORES_ON.items() if any(sym.startswith(p) for p in prefs)), None)
        if not emisor:
            continue
        px = d.get("c") or d.get("px_ask")
        if not px or (d.get("v") or 0) <= 0:
            continue
        o = corp.get(sym[:-1] + "O") or {}
        out.append({"simbolo": sym, "emisor": emisor, "precio_usd_x100": px, "volumen": d.get("v"),
                    "var_dia": d.get("pct_change"), "bid": d.get("px_bid"), "ask": d.get("px_ask"),
                    # misma ON pagada en PESOS (permitida para Jesús con la restricción A 8336)
                    "especie_pesos": sym[:-1] + "O" if o else None,
                    "precio_ars_x100": (o.get("c") or o.get("px_ask")) if o else None})
    return sorted(out, key=lambda x: -(x["volumen"] or 0))[:40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["apertura", "cierre", "semanal", "mensual"], required=True)
    modo = ap.parse_args().modo
    ahora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
    cartera = json.loads((RAIZ / "cartera.json").read_text())

    ctx = {"modo": modo, "generado": ahora.isoformat(), "cartera_actualizada": cartera["actualizado"],
           "perfil": cartera["perfil"]}
    ctx["dolares"] = seguro("dolares", datos.dolares) or {}
    mep = (ctx["dolares"].get("bolsa") or {}).get("venta") or 1.0
    ctx["riesgo_pais"] = seguro("riesgo_pais", datos.riesgo_pais)
    ctx["inflacion_mensual"] = seguro("inflacion", datos.inflacion)
    ctx["plazo_fijo"] = seguro("plazo_fijo", datos.plazo_fijo_tna)
    ctx["cripto"] = seguro("cripto", datos.cripto)
    tec_macro = en_paralelo(datos.tecnico, list(MACRO.values()))
    ctx["macro"] = {n: tec_macro[s] for n, s in MACRO.items() if s in tec_macro}

    paneles = {p: seguro(p, datos.data912, p) or {} for p in ["arg_cedears", "arg_stocks", "arg_bonds", "arg_corp", "arg_notes"]}
    ccl = (ctx["dolares"].get("contadoconliqui") or {}).get("venta")
    ctx["cartera"] = valuar_cartera(cartera, mep, paneles, ccl)

    simbolos_cartera = sorted({p["yahoo"] for p in cartera["posiciones"] if p.get("yahoo")})
    tec_cartera = en_paralelo(datos.tecnico, simbolos_cartera)
    ctx["tecnico_cartera"] = tec_cartera
    ctx["alertas"] = alertas(ctx["cartera"], tec_cartera, cartera["reglas"])

    # Noticias: macro + cada activo de la cartera
    consultas = [(q, l, p) for q, l, p in NOTICIAS_MACRO]
    consultas += [(p["nombre"].replace("CEDEAR ", "") + " acciones", "es-419", "AR")
                  for p in cartera["posiciones"] if p["tipo"] in ("cedear", "accion_ar")]
    ctx["noticias"] = en_paralelo(lambda c: noticias.buscar(c[0], idioma=c[1], pais=c[2],
                                                            dias=2 if modo in ("apertura", "cierre") else 7,
                                                            max_items=5), consultas)
    ctx["noticias"] = {c[0]: v for c, v in ctx["noticias"].items()}

    if modo in ("semanal", "mensual", "apertura"):
        ctx["soberanos_usd"] = {s: paneles["arg_bonds"].get(s) for s in SOBERANOS_USD if paneles["arg_bonds"].get(s)}
        ctx["lecaps_boncaps"] = paneles["arg_notes"]
    if modo in ("semanal", "mensual"):
        universo = sorted(set(CEDEARS_CALIDAD + ADRS_AR) - set(simbolos_cartera))
        tec_univ = en_paralelo(datos.tecnico, universo)
        for s, t in tec_univ.items():
            ced = YAHOO_A_CEDEAR.get(s, s)
            px, _ = precio(paneles["arg_cedears"], ced)
            t["cedear_ars"] = px
        ctx["screening_cedears_adrs"] = tec_univ
        ctx["screening_ons_usd"] = screening_ons(paneles["arg_corp"])
        fcis = {}
        for cat in ("mercadoDinero", "rentaFija"):
            fcis[cat] = seguro(cat, datos.fci, cat)
        ctx["fci_cocos_alternativas"] = {cat: {k: v for k, v in (d or {}).items() if "Cocos" in k and v.get("patrimonio", 0) > 1e6}
                                         for cat, d in fcis.items()}

    ctx["errores_de_datos"] = ERRORES
    salida = RAIZ / "salida"
    salida.mkdir(exist_ok=True)
    (salida / f"contexto_{modo}.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1, default=str))

    if modo == "cierre":
        hist = RAIZ / "historial" / "valor_cartera.csv"
        hist.parent.mkdir(exist_ok=True)
        nueva = not hist.exists()
        with hist.open("a") as fh:
            if nueva:
                fh.write("fecha,total_ars,total_usd,mep\n")
            c = ctx["cartera"]
            fh.write(f"{ahora.date()},{c['total_ars']:.0f},{c['total_usd']:.2f},{mep}\n")

    c = ctx["cartera"]
    print(f"OK modo={modo} total=${c['total_ars']:,.0f} (USD {c['total_usd']:,.0f}) alertas={len(ctx['alertas'])} errores={len(ERRORES)}")


if __name__ == "__main__":
    main()
