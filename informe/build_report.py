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
    try:
        v = float(v)
        return None if math.isnan(v) or math.isinf(v) else round(v, d)
    except Exception: return None

CAMPOS = ["precio", "rsi", "ret_1s", "ret_1m", "ret_3m", "ret_12m", "fuerza_rel_3m", "vol_ratio", "volatilidad", "dist_max52", "dist_sma200",
          "sma20", "sma50", "sma200", "per_fwd", "peg", "crec_ingresos", "crec_bpa", "roe", "margen_op", "fcf_yield", "deuda_capital", "div",
          "potencial_analistas", "n_analistas", "objetivo", "cap", "score_corto", "score_medio", "score_largo", "score_tec", "score_fund",
          "nivel_invalidacion", "soporte", "resistencia", "resistencia_max52", "atr_pct", "dist_min52"]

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
    return o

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
    data = {"fecha": R.get("fecha"), "ultima_sesion": R.get("ultima_sesion"), "universo": R.get("universo"), "con_datos": R.get("con_datos"),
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
    main(*sys.argv[1:4])
