"""Filtro semanal de bolsa: S&P 500 + Nasdaq-100, IBEX 35 y grandes valores europeos.
Tres plazos:
  - Corto (semanas): señales técnicas + fuerza relativa frente a su índice.
  - Medio (meses): técnico 55 % + valoración/crecimiento 45 % (PEG, PER, ventas, BPA, ROE...).
  - Largo (años): calidad del negocio 60 % + valoración 25 % + tendencia de fondo 15 %.
Uso:  python3 screener.py resultados
"""
import json, os, sys, time, warnings
import numpy as np, pandas as pd, yfinance as yf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")

OUT = sys.argv[1] if len(sys.argv) > 1 else "resultados"
os.makedirs(f"{OUT}/graficos", exist_ok=True)

# ---------------- Tu cartera (ticker: precio medio de compra), ordenada por peso ----------------
# Para cambiarla, edita esta lista. None = precio de compra desconocido.
CARTERA = {}
# En GitHub la cartera llega por un secreto (CARTERA_JSON) para no dejarla a la vista.
if os.environ.get("CARTERA_JSON"):
    CARTERA = json.loads(os.environ["CARTERA_JSON"])

# ---------------- Universo ----------------
SP500_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
NDX_EXTRA = ["ASML", "ARM", "PDD", "MELI", "AZN", "TEAM", "ZS", "MDB", "CCEP", "GFS", "MRVL",
             "SHOP", "MSTR", "APP", "DASH", "CDNS", "TTD", "BIDU", "ROKU", "WDAY", "CRWD", "DDOG"]
SP400 = ['AA', 'AAL', 'AAON', 'ACI', 'ACM', 'ADC', 'AEIS', 'AFG', 'AGCO', 'AGNC', 'AHR', 'AIT', 'ALGM', 'ALK', 'ALLY', 'ALSN', 'ALV', 'AM', 'AMG', 'AMH', 'AMKR', 'AN', 'ANF', 'APG', 'APPF', 'AR', 'ARMK', 'ARW', 'ARWR', 'ASB', 'ASH', 'ATI', 'ATR', 'AVAV', 'AVNT', 'AVT', 'AVTR', 'AXTA', 'AYI', 'BAH', 'BBWI', 'BC', 'BCO', 'BDC', 'BHF', 'BILL', 'BIO', 'BJ', 'BMRN', 'BRKR', 'BROS', 'BRX', 'BSY', 'BTSG', 'BURL', 'BWA', 'BWXT', 'BYD', 'CACI', 'CAR', 'CART', 'CAVA', 'CBSH', 'CBT', 'CCK', 'CDE', 'CDP', 'CELH', 'CFR', 'CG', 'CGNX', 'CHDN', 'CHE', 'CHH', 'CHRD', 'CHWY', 'CHYM', 'CLF', 'CLH', 'CMC', 'CNH', 'CNM', 'CNO', 'CNX', 'COKE', 'COLB', 'COLM', 'CORT', 'CR', 'CRBG', 'CROX', 'CRS', 'CRUS', 'CSL', 'CTRE', 'CTVA', 'CUBE', 'CUZ', 'CVLT', 'CW', 'CXT', 'CYTK', 'DAR', 'DBX', 'DCI', 'DINO', 'DKS', 'DLB', 'DOCN', 'DOCS', 'DOCU', 'DT', 'DTM', 'DUOL', 'DY', 'EAT', 'EEFT', 'EGP', 'EHC', 'ELAN', 'ELF', 'ELS', 'ENS', 'ENSG', 'ENTG', 'EPR', 'EQH', 'ESAB', 'ESNT', 'EVR', 'EWBC', 'EXEL', 'EXLS', 'EXP', 'EXPO', 'FAF', 'FBIN', 'FCFS', 'FCN', 'FFIN', 'FHI', 'FHN', 'FIVE', 'FLG', 'FLR', 'FLS', 'FN', 'FNB', 'FND', 'FNF', 'FORM', 'FOUR', 'FR', 'FTI', 'G', 'GAP', 'GATX', 'GBCI', 'GEF', 'GGG', 'GHC', 'GKOS', 'GLPI', 'GME', 'GMED', 'GNTX', 'GPK', 'GWRE', 'GXO', 'H', 'HAE', 'HALO', 'HGV', 'HIMS', 'HL', 'HLI', 'HLNE', 'HOG', 'HOMB', 'HQY', 'HR', 'HRB', 'HUBS', 'HWC', 'HXL', 'HZN', 'IBOC', 'IDA', 'IDCC', 'IESC', 'INGR', 'IPGP', 'IRT', 'ITT', 'JAZZ', 'JEF', 'JHX', 'JLL', 'KBH', 'KBR', 'KD', 'KEX', 'KNF', 'KNSL', 'KNX', 'KRC', 'KRG', 'KRYS', 'KTOS', 'LAD', 'LAMR', 'LEA', 'LECO', 'LFUS', 'LIVN', 'LNTH', 'LOPE', 'LPX', 'LSCC', 'LSTR', 'M', 'MANH', 'MAT', 'MEDP', 'MIDD', 'MKSI', 'MLI', 'MMS', 'MOG-A', 'MOH', 'MORN', 'MP', 'MSA', 'MSM', 'MTDR', 'MTG', 'MTN', 'MTSI', 'MTZ', 'MUR', 'MUSA', 'MZTI', 'NBIX', 'NEU', 'NFG', 'NJR', 'NLY', 'NNN', 'NOV', 'NOVT', 'NTNX', 'NVST', 'NVT', 'NXST', 'NXT', 'NYT', 'OC', 'OGE', 'OGS', 'OHI', 'OLED', 'OLLI', 'ONB', 'ONTO', 'OPCH', 'ORA', 'ORI', 'OSK', 'OVV', 'OZK', 'PAG', 'PATH', 'PAYC', 'PB', 'PBF', 'PCTY', 'PEGA', 'PEN', 'PFGC', 'PII', 'PINS', 'PK', 'PLNT', 'PNFP', 'POR', 'POST', 'PPC', 'PR', 'PRI', 'PSN', 'PVH', 'QLYS', 'R', 'RBA', 'RBC', 'REXR', 'RGA', 'RGEN', 'RGLD', 'RH', 'RIG', 'RLI', 'RMBS', 'RNR', 'ROIV', 'RPM', 'RRC', 'RRX', 'RS', 'RYAN', 'RYN', 'SAIA', 'SAIC', 'SANM', 'SARO', 'SBRA', 'SCI', 'SEIC', 'SF', 'SFM', 'SGI', 'SHC', 'SIGI', 'SIRI', 'SITM', 'SLAB', 'SLGN', 'SLM', 'SMG', 'SMTC', 'SNX', 'SOLS', 'SON', 'SPXC', 'SR', 'SSB', 'SSD', 'ST', 'STAG', 'STRL', 'STWD', 'SUI', 'SWX', 'SYNA', 'TEX', 'THC', 'THG', 'THO', 'TKR', 'TLN', 'TNL', 'TOL', 'TOST', 'TREX', 'TRU', 'TTC', 'TTEK', 'TTMI', 'TXCP', 'TXNM', 'TXRH', 'UBSI', 'UFPI', 'UGI', 'ULS', 'UMBF', 'UNM', 'USFD', 'UTHR', 'VC', 'VFC', 'VIAV', 'VICR', 'VLY', 'VMI', 'VNO', 'VNOM', 'VNT', 'VOYA', 'VVV', 'WAL', 'WCC', 'WEX', 'WFRD', 'WH', 'WHR', 'WING', 'WLK', 'WMG', 'WMS', 'WPC', 'WSO', 'WTFC', 'WTRG', 'WTS', 'WWD', 'XPO', 'XRAY', 'YETI', 'ZION']
EUROPA_EXTRA = ['EN.PA', 'SGO.PA', 'ML.PA', 'PUB.PA', 'HO.PA', 'DSY.PA', 'LR.PA', 'ENGI.PA', 'CA.PA', 'RNO.PA', 'ERF.PA', 'AC.PA', 'BVI.PA', 'SW.PA', 'STMPA.PA', 'AM.PA', 'EDEN.PA', 'ALO.PA', 'GET.PA', 'SPIE.PA', 'TEP.PA', 'FGR.PA', 'BEI.DE', 'HEN3.DE', 'HEI.DE', 'CON.DE', 'DTG.DE', 'P911.DE', 'PAH3.DE', 'MRK.DE', 'FRE.DE', 'SHL.DE', 'VNA.DE', 'RWE.DE', 'EOAN.DE', 'CBK.DE', 'DBK.DE', 'ZAL.DE', 'SY1.DE', 'BNR.DE', 'QIA.DE', 'PUM.DE', 'G1A.DE', 'KGX.DE', 'TLX.DE', 'SRT3.DE', 'ASM.AS', 'BESI.AS', 'IMCD.AS', 'NN.AS', 'AGN.AS', 'ABN.AS', 'RAND.AS', 'UMG.AS', 'KPN.AS', 'AKZA.AS', 'MB.MI', 'FBK.MI', 'TIT.MI', 'SRG.MI', 'TRN.MI', 'MONC.MI', 'CPR.MI', 'BAMI.MI', 'BPE.MI', 'PST.MI', 'A2A.MI', 'REC.MI', 'NEXI.MI', 'IVG.MI', 'RO.SW', 'LONN.SW', 'SIKA.SW', 'GIVN.SW', 'ALC.SW', 'HOLN.SW', 'SREN.SW', 'SLHN.SW', 'PGHN.SW', 'GEBN.SW', 'SCMN.SW', 'LOGN.SW', 'KNIN.SW', 'SOON.SW', 'STMN.SW', 'SGSN.SW', 'LISN.SW', 'UHR.SW', 'AAL.L', 'GLEN.L', 'NG.L', 'VOD.L', 'TSCO.L', 'PRU.L', 'LGEN.L', 'AV.L', 'NWG.L', 'STAN.L', 'CPG.L', 'EXPN.L', 'IMB.L', 'RKT.L', 'HLN.L', 'SSE.L', 'III.L', 'ABF.L', 'BNZL.L', 'HLMA.L', 'IHG.L', 'WTB.L', 'SGE.L', 'AHT.L', 'ANTO.L', 'BT-A.L', 'SMIN.L', 'SN.L', 'ORSTED.CO', 'CARL-B.CO', 'COLO-B.CO', 'MAERSK-B.CO', 'GMAB.CO', 'NSIS-B.CO', 'PNDORA.CO', 'DANSKE.CO', 'ASSA-B.ST', 'SAND.ST', 'HEXA-B.ST', 'ESSITY-B.ST', 'SEB-A.ST', 'SHB-A.ST', 'SWED-A.ST', 'ALFA.ST', 'EVO.ST', 'EPI-A.ST', 'SKF-B.ST', 'HM-B.ST', 'TELIA.ST', 'DNB.OL', 'NHY.OL', 'ORK.OL', 'TEL.OL', 'AKRBP.OL', 'MOWI.OL', 'YAR.OL', 'NESTE.HE', 'KNEBV.HE', 'UPM.HE', 'WRT1V.HE', 'FORTUM.HE', 'STERV.HE', 'SOLB.BR', 'AGS.BR', 'GBLB.BR', 'ARGX.BR', 'ELI.BR', 'ACKB.BR', 'KRZ.IR', 'A5G.IR', 'BIRG.IR']
IBEX_EXTRA = ['CIE', 'VIS', 'EBRO', 'VID', 'FAE', 'PHM', 'ALM', 'CAF', 'TRE', 'GEST', 'ENC', 'EDR', 'LDA', 'MEL', 'OHLA', 'TUB', 'A3M', 'GRE', 'R4', 'ALB', 'CASH', 'PSG', 'ECR', 'DOM', 'AEDAS', 'HOME', 'MVC', 'LRE', 'NHH', 'ATRY']
IBEX = ["SAN", "BBVA", "ITX", "IBE", "CABK", "AMS", "FER", "AENA", "TEF", "REP", "ELE", "NTGY",
        "CLNX", "IAG", "ACS", "SAB", "BKT", "MAP", "GRF", "RED", "ENG", "MRL", "ACX", "IDR", "LOG",
        "MTS", "PUIG", "SCYR", "SLR", "FDR", "ANA", "ANE", "UNI", "ROVI", "COL"]
EUROPA = ["ASML.AS", "MC.PA", "SAP.DE", "SIE.DE", "TTE.PA", "OR.PA", "ALV.DE", "SAN.PA", "AIR.PA",
          "SU.PA", "DTE.DE", "RMS.PA", "CS.PA", "BNP.PA", "EL.PA", "AI.PA", "MUV2.DE", "DB1.DE",
          "ENEL.MI", "ISP.MI", "UCG.MI", "ENI.MI", "RACE.MI", "INGA.AS", "PRX.AS", "ADYEN.AS",
          "AD.AS", "ABI.BR", "BAS.DE", "BAYN.DE", "BMW.DE", "MBG.DE", "VOW3.DE", "ADS.DE", "IFX.DE",
          "DHL.DE", "RHM.DE", "SAF.PA", "DG.PA", "BN.PA", "NOKIA.HE", "STLAM.MI", "KER.PA",
          "NOVO-B.CO", "DSV.CO", "VWS.CO", "NESN.SW", "NOVN.SW", "UBSG.SW", "ZURN.SW",
          "ABBN.SW", "CFR.SW", "AZN.L", "SHEL.L", "HSBA.L", "ULVR.L", "BP.L", "GSK.L", "RIO.L",
          "REL.L", "LSEG.L", "BATS.L", "DGE.L", "RR.L", "BA.L", "BARC.L", "LLOY.L", "ERIC-B.ST",
          "VOLV-B.ST", "ATCO-A.ST", "INVE-B.ST", "EQNR.OL", "HEIA.AS", "PHIA.AS", "WKL.AS",
          "RI.PA", "ORA.PA", "ACA.PA", "GLE.PA", "VIE.PA", "CAP.PA", "ENR.DE", "HNR1.DE",
          "MTX.DE", "G.MI", "PRY.MI", "LDO.MI", "KBC.BR", "UCB.BR", "NDA-FI.HE", "SAMPO.HE"]


def universo():
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sp500.csv")
    sp = pd.read_csv(local if os.path.exists(local) else SP500_URL)
    us = [s.replace(".", "-") for s in sp["Symbol"]] + NDX_EXTRA
    sector_us = dict(zip([s.replace(".", "-") for s in sp["Symbol"]], sp["GICS Sector"]))
    tick = {}
    for t in us: tick[t] = "EE. UU."
    for t in SP400: tick.setdefault(t, "EE. UU.")
    for t in IBEX + IBEX_EXTRA: tick[f"{t}.MC"] = "España"
    for t in EUROPA + EUROPA_EXTRA: tick.setdefault(t, "Europa")
    return tick, sector_us




# ---------------- Indicadores técnicos ----------------
def rsi(c, n=14):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def tecnico(df, ref=None):
    """Indicadores de una acción. ref = serie de cierre del índice de su mercado (fuerza relativa)."""
    c = df["Close"].dropna()
    if len(c) < 260: return None
    v = df["Volume"].reindex(c.index).fillna(0)
    h = df["High"].reindex(c.index) if "High" in df else c
    l = df["Low"].reindex(c.index) if "Low" in df else c
    r = rsi(c)
    s20, s50, s200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    macd = c.ewm(span=12).mean() - c.ewm(span=26).mean()
    hist = macd - macd.ewm(span=9).mean()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().iloc[-1]
    p = c.iloc[-1]
    hi52, lo52 = c.iloc[-252:].max(), c.iloc[-252:].min()
    vm60 = v.iloc[-60:].mean()
    x = dict(precio=p, rsi=r.iloc[-1], rsi_prev=r.iloc[-6], sma20=s20.iloc[-1], sma50=s50.iloc[-1],
             sma200=s200.iloc[-1], sma200_prev=s200.iloc[-21],
             dist_sma50=p / s50.iloc[-1] - 1, dist_sma200=p / s200.iloc[-1] - 1,
             dist_max52=p / hi52 - 1, dist_min52=p / lo52 - 1,
             ret_1s=p / c.iloc[-6] - 1, ret_1m=p / c.iloc[-22] - 1, ret_3m=p / c.iloc[-64] - 1,
             ret_6m=p / c.iloc[-127] - 1, ret_12m=p / c.iloc[-253] - 1,
             macd_hist=hist.iloc[-1], macd_hist_prev=hist.iloc[-2],
             vol_ratio=(v.iloc[-5:].mean() / vm60) if vm60 > 0 else np.nan,
             atr_pct=atr / p, volatilidad=float(c.pct_change().iloc[-252:].std() * np.sqrt(252)),
             golden=bool(s50.iloc[-1] > s200.iloc[-1]),
             golden_reciente=bool((s50 > s200).iloc[-1] and not (s50 > s200).iloc[-30:-10].all()))
    if ref is not None:
        rr = ref.reindex(c.index).ffill()
        x["fuerza_rel_3m"] = x["ret_3m"] - (rr.iloc[-1] / rr.iloc[-64] - 1)
    else:
        x["fuerza_rel_3m"] = np.nan
    # Señales técnicas (base del corto y del medio plazo)
    tend = p > x["sma200"] and x["golden"]
    señales, sc = [], 0.0
    if tend: sc += 2; señales.append("Tendencia alcista (precio > media 200, media 50 > media 200)")
    if tend and 35 <= x["rsi"] <= 52 and x["rsi"] > x["rsi_prev"]:
        sc += 3; señales.append(f"Retroceso en tendencia alcista con el RSI girando al alza ({x['rsi']:.0f})")
    if x["rsi"] < 30:
        sc += 2 if p > x["sma200"] * 0.9 else 1; señales.append(f"Sobreventa (RSI {x['rsi']:.0f})")
    if x["dist_max52"] > -0.02 and x["vol_ratio"] > 1.3:
        sc += 2.5; señales.append("Ruptura de máximos de 52 semanas con volumen")
    if x["macd_hist"] > 0 and x["macd_hist_prev"] <= 0:
        sc += 1.5; señales.append("Cruce alcista del MACD")
    if x["golden_reciente"]: sc += 1.5; señales.append("Cruce dorado reciente (media 50 cruza la de 200)")
    if x["rsi"] > 75: sc -= 2; señales.append(f"Sobrecompra (RSI {x['rsi']:.0f}): riesgo de corrección")
    if x["ret_3m"] > 0: sc += min(x["ret_3m"] * 5, 1.5)
    x["score_tec"], x["señales"] = round(sc, 2), señales
    return x


# ---------------- Fundamentales ----------------
def fundamentales(t):
    i = {}
    for intento in range(3):
        try:
            i = yf.Ticker(t).info or {}
            break
        except Exception:
            time.sleep(2 + intento * 3)
    g = lambda k: i.get(k)
    f = dict(nombre=g("shortName") or g("longName") or t, sector=g("sector"), industria=g("industry"),
             moneda=g("currency"), cap=g("marketCap"), per=g("trailingPE"), per_fwd=g("forwardPE"),
             peg=g("trailingPegRatio") or g("pegRatio"), p_vc=g("priceToBook"), ev_ebitda=g("enterpriseToEbitda"),
             crec_ingresos=g("revenueGrowth"), crec_bpa=g("earningsGrowth"), margen_bruto=g("grossMargins"),
             margen_op=g("operatingMargins"), margen_neto=g("profitMargins"), roe=g("returnOnEquity"),
             roa=g("returnOnAssets"), deuda_capital=g("debtToEquity"), liquidez=g("currentRatio"),
             fcf=g("freeCashflow"), div=g("dividendYield"), payout=g("payoutRatio"), beta=g("beta"),
             objetivo=g("targetMeanPrice"), n_analistas=g("numberOfAnalystOpinions"),
             recomendacion=g("recommendationKey"), precio_info=g("currentPrice") or g("regularMarketPrice"))
    if f["objetivo"] and f["precio_info"]: f["potencial_analistas"] = f["objetivo"] / f["precio_info"] - 1
    if f["fcf"] and f["cap"]: f["fcf_yield"] = f["fcf"] / f["cap"]
    return f


def fundamentales_todos(tickers, cache_path, max_dias=5):
    cache = {}
    if os.path.exists(cache_path):
        try:
            cache = json.load(open(cache_path))
        except Exception:
            cache = {}
    hoy = pd.Timestamp.now()
    out, n = {}, 0
    for t in tickers:
        c = cache.get(t)
        if c and (hoy - pd.Timestamp(c["_fecha"])).days < max_dias and c.get("cap"):
            out[t] = c; continue
        f = fundamentales(t); f["_fecha"] = str(hoy.date()); out[t] = f; cache[t] = f; n += 1
        if n % 25 == 0:
            print(f"  fundamentales descargados: {n} (de {len(tickers)} empresas)", flush=True)
            json.dump(cache, open(cache_path, "w"), default=str)
        time.sleep(0.25)
    json.dump(cache, open(cache_path, "w"), default=str)
    return out


def num(f, k):
    v = f.get(k)
    try:
        v = float(v)
        return None if np.isnan(v) else v
    except (TypeError, ValueError):
        return None


# ---------------- Puntuaciones por plazo ----------------
def score_medio_fund(f):
    """Valoración + crecimiento (lo que ya usábamos)."""
    sc, notas = 0.0, []
    peg, per, pf = num(f, "peg"), num(f, "per"), num(f, "per_fwd")
    if peg and 0.15 <= peg < 1: sc += 3; notas.append(f"PEG {peg:.2f} (<1: crecimiento barato)")
    elif peg and 1 <= peg < 1.5: sc += 1.5; notas.append(f"PEG {peg:.2f} razonable")
    elif peg and peg > 2.5: sc -= 1; notas.append(f"PEG {peg:.2f} exigente")
    if per and pf and 0 < pf < per: sc += 1; notas.append(f"PER futuro ({pf:.1f}) < PER actual ({per:.1f})")
    if per and 0 < per < 15: sc += 1; notas.append(f"PER bajo ({per:.1f})")
    if per and per > 45: sc -= 1
    if per is not None and per < 0: sc -= 1.5; notas.append("Pérdidas (PER negativo)")
    cr, cb = num(f, "crec_ingresos"), num(f, "crec_bpa")
    if cr and cr > 0.10: sc += 1; notas.append(f"Ventas +{cr:.0%}")
    if cb and 0.15 < cb < 2: sc += 1; notas.append(f"BPA +{cb:.0%}")
    if cr is not None and cr < 0: sc -= 1; notas.append(f"Ventas {cr:.0%}")
    roe = num(f, "roe")
    if roe and roe > 0.15: sc += 1; notas.append(f"ROE {roe:.0%}")
    if num(f, "fcf") and num(f, "fcf") > 0: sc += 0.5
    d = num(f, "deuda_capital")
    if d and d > 200: sc -= 1; notas.append(f"Deuda/patrimonio alta ({d:.0f} %)")
    pa = num(f, "potencial_analistas")
    if pa and pa > 0.15 and (num(f, "n_analistas") or 0) >= 5:
        sc += 1; notas.append(f"Analistas: +{pa:.0%} hasta su precio objetivo medio")
    return round(sc, 2), notas


def score_largo(f, x):
    """Calidad del negocio (60 %), valoración (25 %) y tendencia de fondo (15 %)."""
    notas = []
    roe, mo, mn = num(f, "roe"), num(f, "margen_op"), num(f, "margen_neto")
    fy, d, cr, cb = num(f, "fcf_yield"), num(f, "deuda_capital"), num(f, "crec_ingresos"), num(f, "crec_bpa")
    per, pf, peg, ev = num(f, "per"), num(f, "per_fwd"), num(f, "peg"), num(f, "ev_ebitda")
    cal = 0.0
    if roe is not None:
        if roe > 0.20: cal += 2.5; notas.append(f"ROE {roe:.0%} (muy rentable)")
        elif roe > 0.12: cal += 1.5; notas.append(f"ROE {roe:.0%}")
        elif roe < 0.05: cal -= 1
    if mo is not None:
        if mo > 0.25: cal += 2; notas.append(f"Margen operativo {mo:.0%}")
        elif mo > 0.12: cal += 1
        elif mo < 0.05: cal -= 1
    if mn is not None and mn < 0: cal -= 2; notas.append("Pierde dinero")
    if fy is not None:
        if fy > 0.05: cal += 2; notas.append(f"Genera mucha caja (FCF {fy:.1%} de su valor)")
        elif fy > 0.02: cal += 1
        elif fy < 0: cal -= 1.5; notas.append("Caja libre negativa")
    if d is not None:
        if d < 60: cal += 1.5; notas.append(f"Poca deuda ({d:.0f} % del patrimonio)")
        elif d > 200: cal -= 1.5; notas.append(f"Mucha deuda ({d:.0f} % del patrimonio)")
    if cr is not None:
        if cr > 0.10: cal += 1.5; notas.append(f"Ventas +{cr:.0%}")
        elif cr > 0.03: cal += 0.5
        elif cr < 0: cal -= 1
    if cb is not None and 0.08 < cb < 2: cal += 0.5
    val = 0.0
    if pf and pf > 0:
        if pf < 15: val += 2; notas.append(f"PER futuro {pf:.1f}")
        elif pf < 22: val += 1
        elif pf > 40: val -= 1.5
    if peg and 0.15 <= peg < 1.5: val += 1.5
    elif peg and peg > 3: val -= 1
    if ev and 0 < ev < 12: val += 1
    pa = num(f, "potencial_analistas")
    if pa and pa > 0.15 and (num(f, "n_analistas") or 0) >= 8: val += 1
    ten = 0.0
    if x["ret_12m"] > 0: ten += 1
    if x["sma200"] > x["sma200_prev"]: ten += 1; notas.append("Media de 200 sesiones subiendo")
    if x["dist_sma200"] < -0.25: ten -= 2; notas.append("Muy por debajo de su media de 200")
    elif -0.12 <= x["dist_sma200"] <= 0.05: ten += 0.5; notas.append("Precio cerca de su media de 200: no está estirada")
    if x["rsi"] > 75: ten -= 1
    total = max(cal, 0) / 10 * 60 + max(val, 0) / 5.5 * 25 + max(ten, 0) / 2.5 * 15  # sobre 100
    return round(total, 2), round(cal, 2), notas


def score_corto(x, f):
    """Solo técnico + fuerza relativa; descarta empresas en pérdidas y sobrecompra extrema."""
    sc = x["score_tec"]
    fr = x.get("fuerza_rel_3m")
    if fr is not None and not np.isnan(fr):
        sc += max(min(fr * 8, 2), -2)
    if x["vol_ratio"] and x["vol_ratio"] > 1.5 and x["ret_1s"] > 0: sc += 1
    if x["dist_sma50"] > 0 and x["dist_sma50"] < 0.06: sc += 0.5
    if x["rsi"] > 72: sc -= 2
    per = num(f, "per")
    if per is not None and per < 0: sc -= 1
    return round(sc, 2)


def rating_tecnico(x):
    """Resumen técnico estilo Investing/TradingView: medias 20/50/200, RSI y MACD."""
    v = []
    for k in ["sma20", "sma50", "sma200"]:
        v.append(1 if x["precio"] > x[k] else -1)
    v.append(1 if x["rsi"] < 30 else (-1 if x["rsi"] > 70 else 0))
    v.append(1 if x["macd_hist"] > 0 else -1)
    n = sum(v) / len(v)
    etiqueta = ("Compra fuerte" if n > 0.5 else "Compra" if n > 0.1 else "Neutral" if n >= -0.1
                else "Venta" if n >= -0.5 else "Venta fuerte")
    return round(n, 2), etiqueta


def niveles(x):
    """Soporte = media más cercana POR DEBAJO del precio (o mínimo anual); resistencia = media más cercana
    POR ENCIMA (o máximo anual); invalidación = precio − 2 ATR."""
    p = x["precio"]
    medias = [x["sma20"], x["sma50"], x["sma200"]]
    debajo = [m for m in medias if m < p]
    encima = [m for m in medias if m > p]
    soporte = max(debajo) if debajo else p / (1 + x["dist_min52"])
    resistencia = min(encima) if encima else p / (1 + x["dist_max52"])
    return dict(nivel_invalidacion=p * (1 - 2 * x["atr_pct"]), soporte=soporte, resistencia=resistencia,
                resistencia_max52=p / (1 + x["dist_max52"]))


# ---------------- Gráficos ----------------
VERDE, NARANJA, GRIS, AZUL, TINTA = "#1A9E77", "#D9480F", "#A9B4C8", "#2F5BEA", "#0B1220"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#C9D0DB", "axes.labelcolor": TINTA, "xtick.color": "#5B6578",
                     "ytick.color": "#5B6578", "font.size": 10})


def grafico(t, df, nombre, x):
    d = df.dropna().iloc[-260:].copy()
    c = df["Close"].dropna()
    s50, s200, r = c.rolling(50).mean(), c.rolling(200).mean(), rsi(c)
    idx = d.index
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(10, 6.6), sharex=True,
                                     gridspec_kw=dict(height_ratios=[3.2, 1, 1.1], hspace=0.08))
    a1.plot(idx, d["Close"], color=TINTA, lw=1.5, label="Precio")
    a1.plot(idx, s50.reindex(idx), color=AZUL, lw=1.1, label="Media 50 sesiones")
    a1.plot(idx, s200.reindex(idx), color=NARANJA, lw=1.1, label="Media 200 sesiones")
    a1.set_title(f"{nombre} ({t}) · {x['precio']:.2f}", loc="left", fontsize=13, fontweight="bold", color=TINTA)
    a1.legend(frameon=False, fontsize=8.5, loc="upper left"); a1.grid(axis="y", color="#EEF1F5")
    cols = np.where(d["Close"].diff() >= 0, VERDE, GRIS)
    a2.bar(idx, d["Volume"], color=cols, width=1.0); a2.set_ylabel("Volumen", fontsize=8.5)
    a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1e6:.0f}M"))
    a3.plot(idx, r.reindex(idx), color=AZUL, lw=1.2)
    a3.axhspan(70, 100, color=NARANJA, alpha=0.08); a3.axhspan(0, 30, color=VERDE, alpha=0.08)
    a3.axhline(70, color=NARANJA, lw=0.7, ls="--"); a3.axhline(30, color=VERDE, lw=0.7, ls="--")
    a3.set_ylim(10, 90); a3.set_ylabel("RSI 14", fontsize=8.5)
    fig.savefig(f"{OUT}/graficos/{t.replace('.', '_')}.png", dpi=110, bbox_inches="tight")
    plt.close(fig)





# ---------------- Selección por plazo ----------------
SECTOR_MAX_LARGO = 6      # máximo de empresas de un mismo sector en largo plazo
MAX_LARGO, MAX_MEDIO = 40, 30


def _n(v):
    try:
        v = float(v)
        return None if np.isnan(v) else v
    except (TypeError, ValueError):
        return None


def pasa_calidad_estricta(r):
    """Requisitos mínimos del largo plazo (si el dato existe)."""
    roe, mo, fy, d = _n(r.get("roe")), _n(r.get("margen_op")), _n(r.get("fcf_yield")), _n(r.get("deuda_capital"))
    pf, cr = _n(r.get("per_fwd")), _n(r.get("crec_ingresos"))
    financiera = (r.get("sector") in ("Financial Services", "Financials")) and fy is None
    if roe is None or roe < 0.12 or roe > 1.0: return False          # ROE ausente o inflado por patrimonio mínimo
    if pf is None or pf <= 0 or pf > (15 if financiera else 25): return False
    if cr is not None and cr < 0: return False
    if not financiera:
        if mo is None or mo < 0.10: return False
        if fy is None or fy <= 0: return False
        if d is not None and d > 150: return False
    return True


def datos_dudosos(r):
    peg, cb, roe, d = _n(r.get("peg")), _n(r.get("crec_bpa")), _n(r.get("roe")), _n(r.get("deuda_capital"))
    return bool((peg is not None and peg < 0.15) or (cb is not None and cb > 2) or (roe is not None and roe > 1.0)
                or (d is not None and d > 300))


def nota_interes(r, plazo):
    """Para elegir las 10 a analizar a fondo: nota del plazo + coincidencia de señales − datos dudosos."""
    base = {"corto": _n(r.get("score_corto")) or 0, "medio": (_n(r.get("score_medio")) or 0) * 1.5,
            "largo": (_n(r.get("score_largo")) or 0) / 10}[plazo]
    rt = r.get("rating_tecnico")
    base += {"Compra fuerte": 1.5, "Compra": 1, "Neutral": 0, "Venta": -1, "Venta fuerte": -1.5}.get(rt, 0)
    pa, na = _n(r.get("potencial_analistas")), _n(r.get("n_analistas")) or 0
    if pa is not None and na >= 5:
        base += max(min(pa * 5, 1.5), -1.5)
    if datos_dudosos(r): base -= 2
    if (_n(r.get("rsi")) or 50) > 68: base -= 1
    return round(base, 2)


def destacar(df, plazo, n=10, max_sector=2):
    """Las n más interesantes, con como mucho max_sector por sector."""
    d = df.copy()
    d["nota_interes"] = [nota_interes(r, plazo) for _, r in d.iterrows()]
    d = d.sort_values("nota_interes", ascending=False)
    out, cuenta = [], {}
    for t, r in d.iterrows():
        sec = r.get("sector") or "?"
        if cuenta.get(sec, 0) >= max_sector: continue
        cuenta[sec] = cuenta.get(sec, 0) + 1
        out.append(t)
        if len(out) == n: break
    return d.loc[out]


def seleccionar(u):
    peg = pd.to_numeric(u["peg"], errors="coerce")
    capok = pd.to_numeric(u["cap"], errors="coerce").fillna(0) > 2e9
    # LARGO: requisitos estrictos + nota ≥ 70 + máx. 6 por sector + máx. 40
    cand = u[capok & (u["rsi"] <= 72) & (u["score_largo"] >= 70)]
    cand = cand[[pasa_calidad_estricta(r) for _, r in cand.iterrows()]].sort_values("score_largo", ascending=False)
    keep, cnt = [], {}
    for t, r in cand.iterrows():
        sec = r.get("sector") or "?"
        if cnt.get(sec, 0) >= SECTOR_MAX_LARGO: continue
        cnt[sec] = cnt.get(sec, 0) + 1; keep.append(t)
        if len(keep) == MAX_LARGO: break
    largo = cand.loc[keep]
    # MEDIO: PEG 0,15-1,5, fundamentales ≥ 4, sin pérdidas ni ventas cayendo, técnica ≥ 2
    crec = pd.to_numeric(u["crec_ingresos"], errors="coerce")
    per = pd.to_numeric(u["per"], errors="coerce")
    m = u[(u["rsi"] <= 70) & peg.between(0.15, 1.5) & (u["score_fund"] >= 4) & (u["score_tec"] >= 2)
          & ~(crec < 0) & ~(per < 0) & (u["score_medio"] >= 4)]
    medio = m[~m.index.isin(largo.index)].sort_values("score_medio", ascending=False).head(MAX_MEDIO)
    # CORTO: igual que antes
    c = u[(u["rsi"] <= 72) & (u["score_tec"] >= 3) & (u["score_corto"] >= 6)]
    corto = c[~c.index.isin(list(largo.index) + list(medio.index))].sort_values("score_corto", ascending=False)
    dest = {k: destacar(v, k) for k, v in [("corto", corto), ("medio", medio), ("largo", largo)]}
    return corto, medio, largo, dest


def mapa(cand, elegidos):
    fig, ax = plt.subplots(figsize=(10, 5.6))
    m = cand.copy()
    m["peg"] = pd.to_numeric(m["peg"], errors="coerce")
    m = m[(m["peg"] > 0) & (m["peg"] < 5)]
    ax.axvspan(30, 50, color=VERDE, alpha=0.07); ax.axhline(1, color=GRIS, lw=0.8, ls="--")
    base = m[~m.index.isin(elegidos)]
    sel = m[m.index.isin(elegidos)]
    ax.scatter(base["rsi"], base["peg"], s=30, color=GRIS, alpha=0.7)
    ax.scatter(sel["rsi"], sel["peg"], s=70, color=AZUL)
    for t, row in sel.iterrows():
        ax.annotate(t, (row["rsi"], row["peg"]), fontsize=8, xytext=(4, 3), textcoords="offset points", color=TINTA)
    ax.set_xlabel("RSI (14 sesiones)"); ax.set_ylabel("PEG")
    ax.set_title("Seleccionadas (azul) frente al resto: impulso (RSI) y valoración (PEG)", loc="left", fontweight="bold")
    ax.text(31, ax.get_ylim()[1] * 0.95, "Zona de retroceso sano", color=VERDE, fontsize=8.5, va="top")
    fig.savefig(f"{OUT}/graficos/mapa_rsi_peg.png", dpi=110, bbox_inches="tight"); plt.close(fig)


def elegir(df, col, excluir, min_score):
    """Todas las que pasan el corte, ordenadas de mejor a peor (sin repetir entre plazos)."""
    d = df[~df.index.isin(excluir)].sort_values(col, ascending=False)
    return d[d[col] >= min_score]


def _elegir_viejo(df, col, n, excluir, min_score=None):
    d = df[~df.index.isin(excluir)].sort_values(col, ascending=False)
    if min_score is not None: d = d[d[col] >= min_score]
    top = d.head(n)
    if len(top) and set(top.mercado) == {"EE. UU."}:
        extra = d[d.mercado != "EE. UU."].head(1)
        if len(extra) and (min_score is None or extra[col].iloc[0] >= min_score):
            top = pd.concat([top.iloc[:-1], extra])
    return top


def limpio(v):
    if isinstance(v, (np.floating, float)): return None if np.isnan(v) else round(float(v), 4)
    if isinstance(v, np.integer): return int(v)
    if isinstance(v, np.bool_): return bool(v)
    return v


def ficha(t, row, extra=None):
    d = {k: limpio(v) for k, v in row.to_dict().items()}
    d["ticker"] = t
    if extra: d.update({k: limpio(v) for k, v in extra.items()})
    return d


# ---------------- Avisos semanales de la cartera ----------------
# Señales mecánicas al estilo Investing/TradingView. No son consejos personales:
# solo indican cuándo conviene volver a mirar una posición.
HIST_CARTERA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historial_cartera.json")
ORDEN_RATING = ["Venta fuerte", "Venta", "Neutral", "Compra", "Compra fuerte"]


def avisos_cartera(t, df, r, compra, prev, entorno=None):
    """r = fila actual del universo; prev = registro de la semana anterior en el historial (o None)."""
    c = df["Close"].dropna()
    s50, s200 = c.rolling(50).mean(), c.rolling(200).mean()
    p = float(c.iloc[-1])
    # Estado hace 5 sesiones, calculado con los mismos indicadores
    x_ant = tecnico(df.iloc[:-5]) if len(c) > 270 else None
    rat_ant = rating_tecnico(x_ant)[1] if x_ant else (prev or {}).get("rating_tecnico")
    inv_ant = (prev or {}).get("nivel_invalidacion") or (x_ant["precio"] * (1 - 2 * x_ant["atr_pct"]) if x_ant else None)
    rat = r["rating_tecnico"]
    dif = ORDEN_RATING.index(rat) - ORDEN_RATING.index(rat_ant) if rat_ant in ORDEN_RATING else 0
    tendencia = p > s200.iloc[-1] and s50.iloc[-1] > s200.iloc[-1]
    rentab = p / compra - 1 if compra else None
    pot = _n(r.get("potencial_analistas"))
    rojo, ambar, verde = [], [], []
    # --- Señales para replantearse la posición ---
    if inv_ant and p < inv_ant:
        rojo.append(f"Ha cerrado por debajo del nivel de invalidación de la semana pasada ({inv_ant:.2f})")
    if p < s200.iloc[-1] and c.iloc[-6] > s200.iloc[-6]:
        rojo.append("Ha perdido esta semana la media de 200 sesiones (tendencia de fondo)")
    if (s50 < s200).iloc[-1] and not (s50 < s200).iloc[-15:-5].all() and (s50 >= s200).iloc[-15:-5].any():
        rojo.append("Cruce de la muerte reciente: la media de 50 cruza por debajo de la de 200")
    if rat == "Venta fuerte" and rat_ant != "Venta fuerte":
        rojo.append(f"El resumen técnico pasa a Venta fuerte (antes {rat_ant})")
    elif dif <= -2:
        rojo.append(f"El resumen técnico empeora dos escalones: de {rat_ant} a {rat}")
    if rentab is not None and rentab < -0.15:
        rojo.append(f"Pierde un {abs(rentab) * 100:.0f} % desde tu precio de compra (umbral de revisión: −15 %)")
    cb, cv = _n(r.get("crec_bpa")), _n(r.get("crec_ingresos"))
    if cb is not None and cv is not None and cb < 0 and cv < 0:
        rojo.append("Caen a la vez las ventas y el beneficio por acción")
    # --- Atención ---
    if r["rsi"] > 75:
        ambar.append(f"Sobrecompra (RSI {r['rsi']:.0f}): las plataformas lo marcan como zona de posible toma de beneficios")
    if pot is not None and pot < 0:
        ambar.append(f"Cotiza por encima del precio objetivo medio de los analistas ({pot * 100:.0f} %)")
    nivel_inv = p * (1 - 2 * r["atr_pct"])
    if inv_ant and inv_ant <= p < inv_ant * 1.03:
        ambar.append("Está a menos de un 3 % de su nivel de invalidación")
    if dif == -1 and rat in ("Venta", "Neutral"):
        ambar.append(f"El resumen técnico empeora: de {rat_ant} a {rat}")
    # --- Señales técnicas favorables (zona que estas plataformas marcan de compra) ---
    cerca_media = any(0 <= p / m - 1 <= 0.03 for m in (s50.iloc[-1], s200.iloc[-1]))
    if tendencia and cerca_media and 35 <= r["rsi"] <= 55:
        verde.append("Retrocede hasta una media importante (50 o 200) sin romper la tendencia alcista")
    if r["rsi"] < 30 and p > s200.iloc[-1] * 0.95:
        verde.append(f"Sobreventa (RSI {r['rsi']:.0f}) con la tendencia de fondo todavía intacta")
    if p > s200.iloc[-1] and c.iloc[-6] < s200.iloc[-6]:
        verde.append("Recupera esta semana la media de 200 sesiones")
    if r.get("golden_reciente"):
        verde.append("Cruce dorado reciente: la media de 50 cruza por encima de la de 200")
    if rat in ("Compra", "Compra fuerte") and rat_ant in ("Neutral", "Venta", "Venta fuerte"):
        verde.append(f"El resumen técnico mejora a {rat} (antes {rat_ant})")
    if r["dist_max52"] > -0.02 and r["vol_ratio"] > 1.3:
        verde.append("Rompe máximos de 52 semanas con volumen")
    # --- Caída con fundamentales que la respaldan: posible oportunidad de recompra ---
    op = evaluar_oportunidad(r, rentab, p < s200.iloc[-1], entorno or {})
    if op:
        estado = "Posible oportunidad"
    elif rojo:
        estado = "Revisar"
    elif verde and not ambar:
        estado = "Señal favorable"
    elif ambar:
        estado = "Atención"
    else:
        estado = "Sin cambios"
    return dict(estado=estado, avisos_rojo=rojo, avisos_ambar=ambar, avisos_verde=verde, avisos_oportunidad=op or [],
                rating_anterior=rat_ant, nivel_invalidacion_anterior=inv_ant, precio_semana_anterior=float(c.iloc[-6]))


def evaluar_oportunidad(r, rentab, bajo_m200, entorno):
    """Si el valor ha caído con fuerza pero los fundamentales y el entorno lo respaldan, devuelve los motivos;
    si no, None. Es una señal mecánica, no una recomendación."""
    r3, cv, cb = _n(r.get("ret_3m")), _n(r.get("crec_ingresos")), _n(r.get("crec_bpa"))
    sl, pot, na, per = _n(r.get("score_largo")), _n(r.get("potencial_analistas")), _n(r.get("n_analistas")), _n(r.get("per_fwd"))
    caida = (rentab is not None and rentab < -0.10) or (r3 is not None and r3 < -0.15) or bajo_m200
    if not caida:
        return None
    fund_nota = sl is not None and sl >= 60
    fund_alt = (cv is not None and cv > 0.05 and per is not None and 0 < per < 20 and pot is not None and pot > 0.20 and na is not None and na >= 5)
    if not (fund_nota or fund_alt) or (cb is not None and cv is not None and cb < 0 and cv < 0):
        return None
    amp = (entorno.get("amplitud", {}).get(r.get("mercado")) or {}).get("pct_sobre_sma200")
    sec = entorno.get("sectores", {}).get(r.get("sector"))
    if (amp is not None and amp < 0.40) or (sec is not None and sec < -0.08):
        return None
    m = []
    if rentab is not None and rentab < -0.10: m.append(f"Cae un {abs(rentab) * 100:.0f} % desde tu precio de compra")
    elif r3 is not None and r3 < -0.15: m.append(f"Cae un {abs(r3) * 100:.0f} % en 3 meses")
    else: m.append("Cotiza por debajo de su media de 200 sesiones")
    f = []
    if fund_nota: f.append(f"nota de calidad de {sl:.0f}/100")
    if cv is not None and cv > 0: f.append(f"ventas +{cv * 100:.0f} %")
    if per is not None and per > 0: f.append(f"PER futuro de {per:.1f}".replace(".", ","))
    if pot is not None and na: f.append(f"{pot * 100:.0f} % de recorrido según {na:.0f} analistas")
    m.append("Los fundamentales lo respaldan: " + ", ".join(f))
    m.append("Entorno: " + (f"el {amp * 100:.0f} % de su mercado está en tendencia alcista" if amp is not None else "mercado estable")
             + (f" y su sector va {sec * 100:+.1f} % en el mes".replace(".", ",").replace("-", "−") if sec is not None else ""))
    return m


def guardar_historial(fecha, cart):
    try:
        h = json.load(open(HIST_CARTERA))
    except Exception:
        h = {}
    h[fecha] = {c["ticker"]: {k: c.get(k) for k in ["precio", "rentabilidad", "rating_tecnico", "nivel_invalidacion", "rsi", "estado"]}
                for c in cart if not c.get("sin_datos")}
    json.dump(h, open(HIST_CARTERA, "w"), ensure_ascii=False, indent=1, default=str)
    return h


def anterior(h, fecha):
    """Último registro con al menos 3 días de antigüedad (la semana anterior)."""
    f0 = pd.Timestamp(fecha)
    previas = sorted(k for k in h if pd.Timestamp(k) <= f0 - pd.Timedelta(days=3))
    return h[previas[-1]] if previas else {}


def main():
    t0 = time.time()
    tick, sector_us = universo()
    for t in CARTERA:
        tick.setdefault(t, "España" if t.endswith(".MC") else "EE. UU.")
    lista = list(tick)
    print(f"Universo: {len(lista)} valores", flush=True)
    refs = {"EE. UU.": "^GSPC", "España": "^IBEX", "Europa": "^STOXX"}
    data = yf.download(lista + list(refs.values()) + ["^IXIC", "^VIX"], period="5y", interval="1d",
                       group_by="ticker", auto_adjust=True, threads=True, progress=False)
    idxc = {k: data[k]["Close"].dropna() for k in ["^GSPC", "^IXIC", "^IBEX", "^STOXX", "^VIX"] if k in data}
    filas, hist = [], {}
    for t in lista:
        try:
            df = data[t].dropna(how="all")
            x = tecnico(df, idxc.get(refs[tick[t]]))
            if x: x["ticker"], x["mercado"] = t, tick[t]; filas.append(x); hist[t] = df
        except Exception:
            pass
    tec = pd.DataFrame(filas).set_index("ticker")
    print(f"Con datos técnicos: {len(tec)}", flush=True)

    print("Descargando fundamentales de todas las empresas (la primera vez tarda 10-15 min)...", flush=True)
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fundamentales_cache.json")
    fund = fundamentales_todos(list(tec.index), cache)
    fdf = pd.DataFrame.from_dict(fund, orient="index").drop(columns=["_fecha"], errors="ignore")
    u = tec.join(fdf)
    u["nombre"] = u["nombre"].fillna(pd.Series(u.index, index=u.index))
    u["sector"] = u["sector"].fillna(pd.Series({t: sector_us.get(t) for t in u.index}))

    # Puntuaciones
    m = [score_medio_fund(fund.get(t, {})) for t in u.index]
    u["score_fund"] = [a for a, _ in m]; u["notas_medio"] = [b for _, b in m]
    u["score_medio"] = u["score_tec"] * 0.55 + u["score_fund"] * 0.45
    l = [score_largo(fund.get(t, {}), u.loc[t]) for t in u.index]
    u["score_largo"] = [a for a, _, _ in l]; u["calidad"] = [b for _, b, _ in l]; u["notas_largo"] = [c for _, _, c in l]
    u["score_corto"] = [score_corto(u.loc[t], fund.get(t, {})) for t in u.index]
    rt = [rating_tecnico(u.loc[t]) for t in u.index]
    u["rating_num"] = [a for a, _ in rt]; u["rating_tecnico"] = [b for _, b in rt]
    u.drop(columns=["señales", "notas_medio", "notas_largo"]).to_csv(f"{OUT}/universo_completo.csv")

    # Selección por plazo (reglas en seleccionar())
    corto, medio, largo, dest = seleccionar(u)
    capok = pd.to_numeric(u["cap"], errors="coerce").fillna(0) > 2e9
    print(f"Pasan el filtro: corto {len(corto)}, medio {len(medio)}, largo {len(largo)}", flush=True)
    esperar = u[(u["rsi"] > 70) & ((u["score_fund"] >= 4) | (u["score_largo"] >= 60))].sort_values("score_largo", ascending=False).head(5)

    elegidos = list(corto.index) + list(medio.index) + list(largo.index)
    cartera_t = [t for t in CARTERA if t in u.index]
    for t in elegidos + [t for t in cartera_t if t not in elegidos]:
        try:
            grafico(t, hist[t], u.loc[t, "nombre"] or t, u.loc[t])
        except Exception as e:
            print(f"  sin gráfico {t}: {e}")
    mapa(u.sort_values("score_medio", ascending=False).head(80), elegidos)

    contexto = {}
    for k, s in idxc.items():
        contexto[k] = dict(cierre=float(s.iloc[-1]), sem=float(s.iloc[-1] / s.iloc[-6] - 1), mes=float(s.iloc[-1] / s.iloc[-22] - 1),
                           ytd=float(s.iloc[-1] / s[s.index.year < s.index[-1].year].iloc[-1] - 1))
    amplitud = {mk: dict(pct_sobre_sma200=float((g.precio > g.sma200).mean()), n_sobreventa=int((g.rsi < 30).sum()),
                         n_sobrecompra=int((g.rsi > 70).sum()), n=int(len(g))) for mk, g in u.groupby("mercado")}
    sectores = (u.groupby("sector")["ret_1m"].median().sort_values().round(4).dropna().to_dict())

    def bloque(df):
        return [ficha(t, r, niveles(r)) for t, r in df.iterrows()]
    cols_rank = ["mercado", "nombre", "sector", "precio", "rsi", "per", "per_fwd", "peg", "roe", "rating_tecnico", "score_corto", "score_medio", "score_largo"]
    res = dict(fecha=str(pd.Timestamp.now().date()), ultima_sesion=str(data.index[-1].date()), universo=len(lista),
               con_datos=len(u), contexto=contexto, amplitud=amplitud, sectores_1m=sectores,
               corto=bloque(corto), medio=bloque(medio), largo=bloque(largo),
               destacadas={k: bloque(v) for k, v in dest.items()}, esperar_retroceso=bloque(esperar),
               cerca_corte={"corto": [ficha(t, r[cols_rank]) for t, r in u[(u["rsi"] <= 72)].drop(elegidos, errors="ignore").sort_values("score_corto", ascending=False).head(6).iterrows()],
                            "medio": [ficha(t, r[cols_rank]) for t, r in u.drop(elegidos, errors="ignore").sort_values("score_medio", ascending=False).head(6).iterrows()],
                            "largo": [ficha(t, r[cols_rank]) for t, r in u[capok].drop(elegidos, errors="ignore").sort_values("score_largo", ascending=False).head(6).iterrows()]},
               espana_top={k: [ficha(t, r[cols_rank]) for t, r in u[u.mercado == "España"].sort_values(c, ascending=False).head(3).iterrows()]
                           for k, c in [("corto", "score_corto"), ("medio", "score_medio"), ("largo", "score_largo")]},
               sobreventa=[ficha(t, r[["mercado", "nombre", "sector", "precio", "rsi", "dist_sma200", "score_largo"]]) for t, r in u[u.rsi < 30].sort_values("rsi").head(10).iterrows()])
    cart = []
    try:
        h_prev = anterior(json.load(open(HIST_CARTERA)), res["fecha"])
    except Exception:
        h_prev = {}
    for orden, t in enumerate(CARTERA, 1):
        if t not in u.index:
            cart.append(dict(ticker=t, orden_peso=orden, sin_datos=True)); continue
        r = u.loc[t]
        compra = CARTERA[t]
        extra = dict(niveles(r), orden_peso=orden, precio_compra=compra,
                     rentabilidad=(r["precio"] / compra - 1) if compra else None,
                     en_filtro=("corto" if t in corto.index else "medio" if t in medio.index else "largo" if t in largo.index else None))
        try:
            extra.update(avisos_cartera(t, hist[t], r, compra, h_prev.get(t), dict(amplitud=amplitud, sectores=sectores)))
        except Exception as e:
            print(f"  sin avisos {t}: {e}")
        f = ficha(t, r, extra); f["ticker"] = t
        cart.append(f)
        hist[t]["Close"].dropna().iloc[-260:].to_csv(f"{OUT}/graficos/precios_{t.replace('.', '_')}.csv")
    res["cartera"] = cart
    h = guardar_historial(res["fecha"], cart)
    res["historial_cartera"] = {k: h[k] for k in sorted(h)[-12:]}
    # Series de precios para los gráficos interactivos.
    # resultados.json lleva las de destacadas y cartera; series.json, las de todo el universo.
    def serie(t):
        c = hist[t]["Close"].dropna()
        s50, s200 = c.rolling(50).mean(), c.rolling(200).mean()
        c, s50, s200 = c.iloc[-260:], s50.iloc[-260:], s200.iloc[-260:]
        r = lambda x: [None if pd.isna(v) else round(float(v), 3) for v in x]
        out = {"d": [str(i)[:10] for i in c.index], "c": r(c), "m50": r(s50), "m200": r(s200)}
        # Semanal de 5 años (cierre de cada viernes) para la vista de 5 años
        cc = hist[t]["Close"].dropna()
        w = pd.DataFrame({"c": cc, "m50": cc.rolling(50).mean(), "m200": cc.rolling(200).mean(), "f": cc.index},
                         index=cc.index).resample("W-FRI").last().dropna(subset=["c"])
        out["w"] = {"d": [str(i)[:10] for i in w["f"]], "c": r(w["c"]), "m50": r(w["m50"]), "m200": r(w["m200"])}
        return out
    principales = set(sum([list(v.index) for v in dest.values()], [])) | set(CARTERA)
    todas = set(hist)  # todas las del universo: la página solo usa las de sus listas
    series_todas = {}
    for t in todas:
        if t in hist:
            try: series_todas[t] = serie(t)
            except Exception as e: print(f"  sin serie {t}: {e}")
    res["series"] = {t: s for t, s in series_todas.items() if t in principales}
    json.dump(series_todas, open(f"{OUT}/series.json", "w"), separators=(",", ":"))
    print(f"  series para {len(series_todas)} acciones")
    json.dump(res, open(f"{OUT}/resultados.json", "w"), ensure_ascii=False, indent=1, default=str)
    print(f"OK {OUT}/resultados.json  ({(time.time() - t0) / 60:.1f} min)")


if __name__ == "__main__":
    main()
