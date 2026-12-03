"""
Flujo de caja económico del proyecto (misma estructura que la hoja
"ANALISIS FINANCIERO GENERAL" del Excel) y sus indicadores: VAN, TIR, B/C y PRC.
"""
from dataclasses import dataclass, field

import pandas as pd

# Valores del Excel (hoja ANALISIS FINANCIERO GENERAL)
SUPUESTOS_BASE = dict(
    inv_oe1=1190.0, inv_oe2=1116.0, inv_oe3=1250.0, inv_oe4=3430.0, inv_oe5=1510.0,  # USD
    contingencia=False, pct_contingencia=10.0,
    usd_por_sol=0.29,            # tipo de cambio del Excel: 0.29 USD por S/ 1
    aprov=[20.0, 35.0, 50.0, 60.0, 65.0],          # % del ahorro Kanban que se logra cada año
    adicionales=[900.0, 1300.0, 1700.0, 2100.0, 2500.0],  # USD: FEFO, ABC, SLP y ERI
    costo_op=2000.0, depreciacion=900.0, ir=29.5,
    rf=4.5, beta=0.0095, prima=2.4, riesgo_pais=1.32,  # CAPM, en %
)


def cok_capm(rf, beta, prima, riesgo_pais):
    """COK = Rf + β × (Rm − Rf) + riesgo país (todo en %)."""
    return (rf + beta * prima + riesgo_pais) / 100


def tir(flujos, lo=-0.99, hi=10.0, it=200):
    f = lambda r: sum(c / (1 + r) ** t for t, c in enumerate(flujos))
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


@dataclass
class Resultado:
    tabla: pd.DataFrame
    flujos: list
    inversion: float
    cok: float
    van: float
    tir: float | None
    bc: float
    prc: float | None          # años, con decimales
    prc_anio: int | None       # año en que el acumulado se vuelve positivo
    acumulado: list = field(default_factory=list)


def calcular(s: dict, ahorro_kanban_soles: float, factor_ahorro: float = 1.0) -> Resultado:
    anios = [1, 2, 3, 4, 5]
    inversion = s["inv_oe1"] + s["inv_oe2"] + s["inv_oe3"] + s["inv_oe4"] + s["inv_oe5"]
    if s["contingencia"]:
        inversion *= 1 + s["pct_contingencia"] / 100
    cok = cok_capm(s["rf"], s["beta"], s["prima"], s["riesgo_pais"])
    ahorro_usd = ahorro_kanban_soles * s["usd_por_sol"] * factor_ahorro

    kanban = [ahorro_usd * a / 100 for a in s["aprov"]]
    adic = list(s["adicionales"])
    total = [k + a for k, a in zip(kanban, adic)]
    costo = [s["costo_op"]] * 5
    dep = [s["depreciacion"]] * 5
    ebit = [t - c - d for t, c, d in zip(total, costo, dep)]
    imp = [max(e, 0) * s["ir"] / 100 for e in ebit]
    neta = [e - i for e, i in zip(ebit, imp)]
    flujo = [n + d for n, d in zip(neta, dep)]
    flujos = [-inversion] + flujo
    desc = [c / (1 + cok) ** t for t, c in enumerate(flujos)]
    acum, a = [], 0.0
    for v in desc:
        a += v
        acum.append(a)

    van = acum[-1]
    vp_ingresos = sum(desc[1:])
    bc = vp_ingresos / inversion if inversion else float("nan")
    prc, prc_anio = None, None
    for t in range(1, 6):
        if acum[t] >= 0:
            prc_anio = t
            prc = (t - 1) + (-acum[t - 1]) / desc[t] if desc[t] else float(t)
            break

    filas = {
        "Ahorro Kanban (OE1)": [None] + kanban,
        "(+) Ahorros adicionales FEFO, ABC, SLP y ERI": [None] + adic,
        "Ahorros operativos totales": [None] + total,
        "(−) Costos operativos incrementales": [None] + [-c for c in costo],
        "(−) Depreciación": [None] + [-d for d in dep],
        "Utilidad operativa (EBIT)": [None] + ebit,
        f"(−) Impuesto a la renta ({s['ir']:.1f} %)": [None] + [-i for i in imp],
        "Utilidad operativa neta": [None] + neta,
        "(+) Depreciación": [None] + dep,
        "(−) Inversión inicial": [-inversion] + [None] * 5,
        "FLUJO DE CAJA ECONÓMICO": flujos,
        "Flujo actualizado (al COK)": desc,
        "Flujo actualizado acumulado": acum,
    }
    tabla = pd.DataFrame(filas, index=["Año 0"] + [f"Año {t}" for t in anios]).T
    return Resultado(tabla, flujos, inversion, cok, van, tir(flujos), bc, prc, prc_anio, acum)


def semaforo(r: Resultado):
    """Criterios del semáforo financiero del proyecto (hoja SEMAFORO)."""
    est = {}
    est["VAN"] = "verde" if r.van > 0 else "rojo"
    if r.tir is None:
        est["TIR"] = "rojo"
    else:
        est["TIR"] = "verde" if r.tir >= 2 * r.cok else "amarillo" if r.tir >= r.cok else "rojo"
    est["B/C"] = "verde" if r.bc >= 1.5 else "amarillo" if r.bc >= 1 else "rojo"
    if r.prc is None:
        est["PRC"] = "rojo"
    else:
        est["PRC"] = "verde" if r.prc <= 2.5 else "amarillo" if r.prc <= 5 else "rojo"
    if "rojo" in est.values():
        general = "rojo"
    elif "amarillo" in est.values():
        general = "amarillo"
    else:
        general = "verde"
    return est, general
