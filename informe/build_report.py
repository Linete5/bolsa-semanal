#!/usr/bin/env python3
"""Genera data.json para el informe interactivo a partir de los resultados del filtro
y del contenido redactado (contenido.json).
Uso: python3 build_report.py <carpeta_resultados> <contenido.json> <carpeta_salida>"""
import json, os, re, shutil, sys, csv, math

SECT = {"Technology": "Tecnología", "Healthcare": "Salud", "Industrials": "Industria", "Consumer Cyclical": "Consumo cíclico",
        "Consumer Defensive": "Consumo básico", "Financial Services": "Financiero", "Energy": "Energía", "Basic Materials": "Materiales",
        "Utilities": "Utilities", "Real Estate": "Inmobiliario", "Communication Services": "Comunicación"}
ARREGLOS = [(r"^V\.F\.$", "VF Corp"), (r"KON\.PHILIPS", "Philips"), (r"^NVIDIA$", "Nvidia"), (r"^Opera Limited$", "Opera"), (r"^Banco Santander$", "Santander"), (r" Incorporat$", ""), (r" Ord .*", ""), (r" \(REI.*", ""), (r"^Publicis Groupe$", "Publicis"), (r"^Principal Financial Group$", "Principal Financial"), (r"^Acciones Iberdrola", "Iberdrola"), (r" \(D/B/A\)", ""),
    (r"Mettler-Toledo International.*", "Mettler-Toledo"), (r"Tecnicas Reunidas", "Técnicas Reunidas"), (r"International Business Machines", "IBM"),
    (r"Royal Caribbean Cruises", "Royal Caribbean"), (r" Companies Incorporated", ""), (r"Tractor Supply Company", "Tractor Supply"),
    (r"Ollie's Bargain Outlet Holdings", "Ollie's Bargain Outlet"), (r"^3M Company", "3M"), (r"Veralto Corp", "Veralto"),
    (r"GE HealthCare Technologies", "GE HealthCare"), (r"Costco Wholesale", "Costco"), (r"Verizon Communications", "Verizon"),
    (r"Travel Leisure Co\.", "Travel + Leisure"), (r"Arthur J\. Gallagher & Co\.", "Arthur J. Gallagher"), (r" Group Company$", " Group"),
    (r"Abercrombie & Fitch Company", "Abercrombie & Fitch"), (r"^EDENRED$", "Edenred"), (r" Group Inc$", ""), (r" \(The\)", ""),
    (r"The Hartford Insurance Group.*", "The Hartford"), (r"^TOTALENERGIES$", "TotalEnergies"), (r" N$", ""), (r" N O\.N\.$", ""),
    (r" Ord Shs.*", ""), (r"Astrazeneca", "AstraZeneca"), (r"^UNICREDIT$", "UniCredit"), (r"ExxonMobil Holdings", "ExxonMobil"),
    (r" and Company$", ""), (r"Amazon\.com", "Amazon"), (r", Incorporated$", ""), (r" Incorporated$", ""), (r",$", ""), (r"^GRIFOLS$", "Grifols"),
    (r" & Co\. KGaA", ""), (r" AB ser\. B$", ""), (r" Co\.$", ""), (r" Corporatio$", ""), (r" Company$", ""), (r" Sa$", ""), (r" Holdings$", ""),
    (r",Rie A$", ""), (r" Energy Group$", ""), (r" It Group$", ""), (r"Hannover Rueck", "Hannover Re"), (r"^ACS,ACTIVIDADES.*", "ACS")]

def nombre(r):
    n = " ".join((r.get("nombre") or r["ticker"]).split())
    for suf in [", Inc.", " Inc.", " Corporation", " Corp.", " plc (Ireland)", " Ltd.", " N.V.", ", S.A.", " S.A.", " S.A", " AG", " SE", " PLC", " plc"]:
        n = n.replace(suf, "")
    n = re.sub(r" Inc$", "", n)
    if n.isupper() and " " in n: n = n.title()
    for a, b in ARREGLOS: n = re.sub(a, b, n).strip()
    return n.strip(" ,")

def num(v, d=4):
    if isinstance(v, str) and v in ("True", "False"): return 1.0 if v == "True" else 0.0
    try:
        v = float(v)
        return None if math.isnan(v) or math.isinf(v) else round(v, d)
    except Exception: return None

CAMPOS = ["precio", "rsi", "ret_1s", "ret_1m", "ret_3m", "ret_12m", "fuerza_rel_3m", "vol_ratio", "volatilidad", "dist_max52", "dist_sma200",
          "sma20", "sma50", "sma200", "per_fwd", "peg", "crec_ingresos", "crec_bpa", "roe", "margen_op", "fcf_yield", "deuda_capital", "div",
          "potencial_analistas", "n_analistas", "objetivo", "cap", "score_corto", "score_medio", "score_largo", "score_tec", "score_fund",
          "nivel_invalidacion", "soporte", "resistencia", "resistencia_max52", "atr_pct", "dist_min52",
          "ret_6m", "dist_sma50", "rsi_prev", "macd_hist", "macd_hist_prev", "golden", "golden_reciente", "per", "p_vc", "ev_ebitda",
          "margen_bruto", "margen_neto", "roa", "liquidez", "payout", "beta", "calidad", "precio_info"]

def _r(v): return None if v is None else round(v, 4)

def niveles(o):
    """Niveles técnicos mecánicos (estilo TradingView/Investing) para corto, medio y largo plazo."""
    p = o.get("precio")
    if not p: return None
    atr = (o.get("atr_pct") or (o.get("volatilidad") or 0.35) / 16) * p
    s20, s50, s200 = o.get("sma20"), o.get("sma50"), o.get("sma200")
    inv, r1, mx, obj_an = o.get("nivel_invalidacion"), o.get("resistencia"), o.get("resistencia_max52"), o.get("objetivo")
    def plan(lo, hi, stop, cands, extra=None):
        mid = (lo + hi) / 2
        riesgo = max(mid - stop, 0.5 * atr)
        c = sorted(v for v in cands if v and v > mid + 0.8 * riesgo)
        o1 = c[0] if c else mid + 2 * riesgo
        c2 = [v for v in c if v > o1 * 1.03]
        o2 = c2[0] if c2 else max(mid + 3 * riesgo, o1 + riesgo)
        if p > hi * 1.005: est = "encima"
        elif p < lo * 0.995: est = "debajo"
        else: est = "en_zona"
        d = {"lo": _r(lo), "hi": _r(hi), "stop": _r(stop), "o1": _r(o1), "o2": _r(o2), "rr": round((o1 - mid) / riesgo, 2),
             "estado": est, "dist": round(p / (hi if est == "encima" else lo) - 1, 4), "perdida": round(stop / mid - 1, 4),
             "gan1": round(o1 / mid - 1, 4), "gan2": round(o2 / mid - 1, 4)}
        if extra: d.update(extra)
        return d
    out = {}
    def zona(b, ancho, soportes, kmax):
        """Zona alrededor de la media; si el precio ya ha caído por debajo, zona entre el siguiente soporte y el precio."""
        lo, hi = b - ancho, b + ancho
        if p < lo:
            sop = [m for m in soportes if m and m < p]
            lo2 = max(sop) if sop else p - 1.5 * atr
            lo, hi = min(max(lo2, p - kmax * atr), p - 0.5 * atr), p
            return lo, hi, _r(b)
        return lo, hi, None
    # Corto: retroceso a la media de 20 (± media ATR); stop en la invalidación si es razonable
    lo, hi, conf = zona(s20 or o.get("soporte") or p, 0.5 * atr, [s50, o.get("soporte"), s200], 1.5)
    mid = (lo + hi) / 2
    stop = inv if inv and inv < lo - 0.25 * atr and atr <= mid - inv <= 4 * atr else lo - 1.5 * atr
    rup = mx if (mx and o.get("dist_max52") is not None and o["dist_max52"] > -0.04) else None
    out["corto"] = plan(lo, hi, stop, [r1, mx, s20 if s20 and s20 > p else None], {"ruptura": _r(rup), "confirmacion": conf, "base": "media de 20 sesiones"})
    # Medio: retroceso a la media de 50 (± 1 ATR); stop bajo la media de 200 con un máximo del 20 %
    lo, hi, conf = zona(s50 or s20 or p, atr, [s200, o.get("dist_min52") is not None and p / (1 + o["dist_min52"])], 2)
    mid = (lo + hi) / 2
    stop = s200 * 0.97 if s200 and s200 * 0.97 < lo - 0.5 * atr and s200 * 0.97 >= mid * 0.80 else max(lo - 3 * atr, mid * 0.82)
    stop = min(stop, lo - 0.5 * atr)
    out["medio"] = plan(lo, hi, stop, [mx, obj_an, s50 if s50 and s50 > p else None], {"confirmacion": conf, "base": "media de 50 sesiones"})
    # Largo: acumulación escalonada entre la media de 200 y la de 50; revisión de tesis si pierde un 10 % la de 200
    if s200 and s50:
        lo, hi = sorted([s200, max(s200, min(s50, s200 * 1.08))])
        if hi - lo < atr: hi = lo + atr
    else:
        lo, hi = p * 0.9, p
    out["largo"] = {"lo": _r(lo), "hi": _r(hi), "revisar": _r((s200 or lo) * 0.90), "obj": _r(obj_an),
                    "estado": "encima" if p > hi * 1.005 else "debajo" if p < lo * 0.995 else "en_zona",
                    "dist": round(p / (hi if p > hi else lo) - 1, 4), "gan_obj": round(obj_an / p - 1, 4) if obj_an else None}
    return out

def fila(r):
    o = {"t": r["ticker"], "n": nombre(r), "s": SECT.get(r.get("sector"), r.get("sector") or "—"), "m": r.get("mercado") or "",
         "mon": r.get("moneda") or "", "rt": r.get("rating_tecnico"), "rec": r.get("recomendacion"), "ind": r.get("industria") or ""}
    for k in CAMPOS: o[k] = num(r.get(k))
    p, atr = o["precio"], o["atr_pct"]
    if o["nivel_invalidacion"] is None and p and atr: o["nivel_invalidacion"] = round(p * (1 - 2 * atr), 4)
    if o["soporte"] is None and p:
        debajo = [m for m in (o["sma20"], o["sma50"], o["sma200"]) if m and m < p]
        o["soporte"] = max(debajo) if debajo else (p / (1 + o["dist_min52"]) if o["dist_min52"] is not None else None)
    if o["resistencia_max52"] is None and p and o["dist_max52"] is not None: o["resistencia_max52"] = round(p / (1 + o["dist_max52"]), 4)
    for k_src, k in (("señales", "sen"), ("notas_medio", "nmed"), ("notas_largo", "nlar")):
        v = r.get(k_src)
        if isinstance(v, str) and v.startswith("["):
            try: v = json.loads(v.replace("'", '"'))
            except Exception: v = None
        if isinstance(v, list) and v: o[k] = v
    o["niv"] = niveles(o)
    return o

def solo_niveles(res_dir):
    """python3 build_report.py --niveles <res_dir>: imprime los niveles de las destacadas para redactar las fichas."""
    R = json.load(open(os.path.join(res_dir, "resultados.json")))
    for k in ("corto", "medio", "largo"):
        print(f"== {k}")
        for d in R["destacadas"][k]:
            o = fila(d); n = o["niv"][k]
            print(d["ticker"], o["precio"], json.dumps(n, ensure_ascii=False))
    for c in R["cartera"]:
        o = fila(c); print("cartera", c["ticker"], o["precio"], json.dumps(o["niv"]["medio"], ensure_ascii=False))

def main(res_dir, cont_path, out):
    R = json.load(open(os.path.join(res_dir, "resultados.json")))
    C = json.load(open(cont_path))
    os.makedirs(os.path.join(out, "img"), exist_ok=True)
    U = {}
    with open(os.path.join(res_dir, "universo_completo.csv")) as f:
        for r in csv.DictReader(f):
            r["ticker"] = r.get("ticker") or r.get("") or r[list(r)[0]]
            U[r["ticker"]] = r
    def filas(lst):
        out_ = []
        for d in lst:
            base = dict(U.get(d["ticker"], {})); base.update({k: v for k, v in d.items() if v is not None})
            out_.append(fila(base))
        return out_
    dest = {k: [d["ticker"] for d in R["destacadas"][k]] for k in ("corto", "medio", "largo")}
    listas = {k: filas(R[k]) for k in ("corto", "medio", "largo")}
    listas["corto"].sort(key=lambda x: -(x["score_corto"] or 0))
    series = R.get("series", {})
    cart = []
    for c in R["cartera"]:
        f = fila(c)
        f.update({k: c.get(k) for k in ["orden_peso", "precio_compra", "rentabilidad", "en_filtro", "estado", "avisos_rojo", "avisos_ambar",
                                         "avisos_verde", "avisos_oportunidad", "rating_anterior", "nivel_invalidacion_anterior", "precio_semana_anterior"]})
        cart.append(f)
    graf = os.path.join(res_dir, "graficos")
    need = set(sum(dest.values(), [])) | {c["t"] for c in cart}
    for t in need:
        fn = t.replace(".", "_")
        if t not in series:
            pc = os.path.join(graf, f"precios_{fn}.csv")
            if os.path.exists(pc):
                rows = list(csv.reader(open(pc)))[1:]
                series[t] = {"d": [r[0][:10] for r in rows], "c": [num(r[1], 3) for r in rows]}
        png = os.path.join(graf, fn + ".png")
        if t not in series and os.path.exists(png): shutil.copy(png, os.path.join(out, "img", fn + ".png"))
    # Series del resto de acciones de las listas: un archivo por acción, se cargan al abrir la ficha
    extra = []
    sp = os.path.join(res_dir, "series.json")
    if os.path.exists(sp):
        os.makedirs(os.path.join(out, "series"), exist_ok=True)
        enlistas = set()
        for v in R.values():
            for w in (v.values() if isinstance(v, dict) else [v]):
                if isinstance(w, list): enlistas |= {x["ticker"] for x in w if isinstance(x, dict) and x.get("ticker")}
        for t, s in json.load(open(sp)).items():
            if t not in enlistas or (t in need and t in series): continue
            json.dump(s, open(os.path.join(out, "series", t.replace(".", "_") + ".json"), "w"), separators=(",", ":"))
            extra.append(t)
    data = {"series_extra": sorted(extra), "fecha": R.get("fecha"), "ultima_sesion": R.get("ultima_sesion"), "universo": R.get("universo"), "con_datos": R.get("con_datos"),
            "contexto": R["contexto"], "amplitud": R["amplitud"], "sectores_1m": {SECT.get(k, k): v for k, v in R["sectores_1m"].items()},
            "listas": listas, "destacadas": dest, "cartera": cart, "historial": R.get("historial_cartera", {}),
            "series": {t: s for t, s in series.items() if t in need}, "contenido": C,
            "imagenes": sorted(os.listdir(os.path.join(out, "img")))}
    json.dump(data, open(os.path.join(out, "data.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    tpl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    if os.path.exists(tpl):
        html = open(tpl, encoding="utf-8").read().replace("<title>Informe semanal de bolsa</title>", f"<title>Informe de bolsa {C['semana']}</title>")
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(html)
    print("data.json:", os.path.getsize(os.path.join(out, "data.json")) // 1024, "KB;", len(data["imagenes"]), "imágenes;", len(data["series"]), "series")

if __name__ == "__main__":
    if sys.argv[1] == "--niveles": solo_niveles(sys.argv[2])
    else: main(*sys.argv[1:4])
