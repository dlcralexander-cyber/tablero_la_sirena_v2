
"""
Carga de datos y cálculo de indicadores. Es la ÚNICA fuente de cifras del tablero:
Streamlit y Dash leen de aquí, así ambas versiones muestran exactamente lo mismo.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
FECHA_CORTE = pd.Timestamp("2026-10-27")


def _serie(nombre: str) -> pd.Series:
    return pd.read_csv(DATA / nombre, index_col=0)["valor"].astype(float)


@lru_cache(maxsize=None)
def cargar() -> dict:
    """Lee todos los CSV una sola vez."""
    leer = lambda n, **k: pd.read_csv(DATA / n, **k)
    return {
        "base": _serie("linea_base.csv"),
        "mensual": leer("mensual_2025.csv", parse_dates=["fecha"]),
        "o1": leer("obj1_kanban.csv"),
        "o1_res": _serie("obj1_resultados.csv"),
        "o1_comp": leer("obj1_comparativo.csv"),
        "o1_proc": leer("obj1_proceso.csv"),
        "o2_proy": leer("obj2_proyeccion_2026.csv", parse_dates=["fecha"]),
        "o2_curva": leer("obj2_curva_fefo.csv"),
        "o2_res": _serie("obj2_resultados.csv"),
        "o3": leer("obj3_antiguedad.csv"),
        "o3_res": _serie("obj3_resultados.csv"),
        "o3_estr": leer("obj3_estrategias.csv"),
        "o4": leer("obj4_pq.csv"),
        "o4_res": _serie("obj4_resultados.csv"),
        "o4_layout": leer("obj4_layout.csv"),
        "o4_proc": leer("obj4_proceso.csv"),
        "o5_conteos": leer("obj5_conteos.csv"),
        "o5_base": leer("obj5_linea_base.csv"),
        "o5_causas": leer("obj5_causas_base.csv"),
        "o5_res": _serie("obj5_resultados.csv"),
        "sim_stock": leer("sim_stock_diario.csv", parse_dates=["fecha"]),
        "sim_lotes": leer("sim_lotes_fefo.csv", parse_dates=["fecha_vencimiento"]),
        "sim_prod": leer("sim_productividad.csv", parse_dates=["fecha"]),
    }


# ----------------------------------------------------------------------------
# Definición de los objetivos (texto del planteamiento del proyecto)
# ----------------------------------------------------------------------------
OBJETIVO_GENERAL = ("Reducir el índice de vejez del inventario del 18.03 % al 5.00 %, mediante el diseño "
                    "e implementación de herramientas de ingeniería de gestión de operaciones y control de inventarios.")

OBJETIVOS = {
    1: dict(nombre="Sistema Kanban de reposición", corto="Kanban + ROP + EOQ",
            motivo="Compras por encima de la demanda real",
            enunciado="Reducir los días de inventario de los SKU estrella mediante un sistema Kanban de "
                      "reposición con punto de reorden (ROP) y lote económico (EOQ).",
            indicador="Días de inventario", formula="Inventario promedio / costo de ventas × 360"),
    2: dict(nombre="Sistema FEFO con trazabilidad por lote", corto="FEFO + QR",
            motivo="Presencia de inventario vencido almacenado",
            enunciado="Reducir el inventario vencido almacenado aplicando el sistema FEFO con trazabilidad "
                      "por lote y fecha de vencimiento.",
            indicador="Índice de inventario vencido", formula="Valor vencido / valor total del inventario"),
    3: dict(nombre="Clasificación ABC y análisis de antigüedad", corto="ABC + antigüedad",
            motivo="Falta de gestión de existencias con baja rotación",
            enunciado="Reducir el porcentaje de inventario sin rotación mediante el análisis de antigüedad "
                      "y la clasificación ABC.",
            indicador="% de inventario sin rotación", formula="Valor sin movimiento > 90 días / valor del inventario"),
    4: dict(nombre="Planificación Sistemática de Distribución", corto="SLP",
            motivo="Almacenamiento inadecuado",
            enunciado="Reducir el índice de mercadería dañada de 2.37 % a 1.10 % mediante la redistribución del "
                      "almacén de Lurín con SLP y el análisis P-Q para la asignación de zonas.",
            indicador="Índice de mercadería dañada", formula="Valor dañado / valor total del inventario"),
    5: dict(nombre="Codificación de ubicaciones e inventarios cíclicos", corto="Codificación + conteos ABC",
            motivo="Falta de control del inventario físico",
            enunciado="Incrementar la exactitud del registro de inventario (ERI) mediante la estandarización "
                      "de la codificación de ubicaciones y los inventarios cíclicos ABC.",
            indicador="Exactitud del registro de inventario (ERI)",
            formula="Ítems con registro = conteo físico / ítems contados"),
}


# ----------------------------------------------------------------------------
# Resumen general
# ----------------------------------------------------------------------------
@dataclass
class General:
    vejez_asis: float
    vejez_tobe: float
    meta_vejez: float
    riesgo_asis: float
    riesgo_tobe: float
    inventario_total: float
    componentes: pd.DataFrame


def _logro(asis, tobe_excel, f):
    """Valor To-Be de un escenario: f = 1 reproduce el Excel, f = 0 deja la situación actual."""
    return max(asis - (asis - tobe_excel) * f, 0.0)


def general(f2: float = 1.0, f3: float = 1.0, f4: float = 1.0) -> General:
    """f2, f3, f4 = grado de logro de los objetivos 2, 3 y 4 frente a lo planteado en el Excel (1 = 100 %)."""
    d = cargar()
    b = d["base"]
    total = b["inventario_total"]
    venc_tobe = _logro(b["vencido"], d["o2_proy"]["vencido"].iloc[-1], f2)                 # dic-26, Obj. 2
    dan_tobe = _logro(b["danado"], d["o4_res"]["valor_danado_tobe"], f4)                   # Obj. 4
    sinrot_tobe = _logro(b["sin_rotacion"], d["o3_res"]["pct_sin_rotacion_tobe"] * total, f3)  # meta 5 % (Obj. 3)
    comp = pd.DataFrame({
        "componente": ["Vencido", "Dañado", "Sin rotación"] * 2,
        "escenario": ["As-Is"] * 3 + ["To-Be"] * 3,
        "soles": [b["vencido"], b["danado"], b["sin_rotacion"], venc_tobe, dan_tobe, sinrot_tobe],
    })
    comp["pct"] = comp["soles"] / total
    riesgo_asis = b["vencido"] + b["danado"] + b["sin_rotacion"]
    riesgo_tobe = venc_tobe + dan_tobe + sinrot_tobe
    return General(riesgo_asis / total, riesgo_tobe / total, b["meta_vejez"],
                   riesgo_asis, riesgo_tobe, total, comp)


def cuadro_objetivos() -> pd.DataFrame:
    """Cuadro comparativo As-Is vs To-Be de los 5 objetivos (valores numéricos)."""
    d = cargar()
    r1, r2, r3, r4, r5 = d["o1_res"], d["o2_res"], d["o3_res"], d["o4_res"], d["o5_res"]
    filas = [
        # n, indicador, unidad, as_is, to_be, referencia, mejor (menor/mayor)
        (1, "Días de inventario (SKU estrella)", "días", r1["dias_asis"], r1["dias_tobe"], 30.0, "menor"),
        (2, "Índice de inventario vencido", "%", r2["indice_asis_prom"], r2["indice_tobe_prom"], r2["estandar"], "menor"),
        (3, "% de inventario sin rotación", "%", r3["pct_sin_rotacion_asis"], r3["pct_sin_rotacion_tobe"], 0.02, "menor"),
        (4, "Índice de mercadería dañada", "%", r4["indice_asis"], r4["indice_tobe"], 0.03, "menor"),
        (5, "Exactitud del registro (ERI)", "%", r5["eri_base"], r5["eri_final"], r5["meta"], "mayor"),
    ]
    t = pd.DataFrame(filas, columns=["n", "indicador", "unidad", "as_is", "to_be", "referencia", "mejor"])
    t["herramienta"] = t["n"].map(lambda n: OBJETIVOS[n]["corto"])
    t["mejora_rel"] = t.apply(lambda r: (r.as_is - r.to_be) / r.as_is if r.mejor == "menor"
                              else (r.to_be - r.as_is) / r.as_is, axis=1)
    return t


def formato(valor, unidad):
    if pd.isna(valor):
        return "—"
    return f"{valor:.1f} d" if unidad == "días" else f"{valor:.2%}"


def cuadro_objetivos_texto() -> pd.DataFrame:
    t = cuadro_objetivos()
    return pd.DataFrame({
        "Objetivo": [f"OE{n}" for n in t["n"]],
        "Herramienta": t["herramienta"],
        "Indicador": t["indicador"],
        "As-Is": [formato(v, u) for v, u in zip(t["as_is"], t["unidad"])],
        "To-Be": [formato(v, u) for v, u in zip(t["to_be"], t["unidad"])],
        "Referencia": [formato(v, u) for v, u in zip(t["referencia"], t["unidad"])],
        "Mejora relativa": [f"{m:.1%}" for m in t["mejora_rel"]],
    })


def evaluacion_economica() -> pd.DataFrame:
    d = cargar()
    r1, r2, r4 = d["o1_res"], d["o2_res"], d["o4_res"]
    t = pd.DataFrame([
        ["OE1", "Kanban + ROP + EOQ", None, r1["ahorro_costo_mantener"], "Menor costo de mantener inventario"],
        ["OE2", "FEFO + QR", r2["inversion"], r2["perdida_evitada"], "Pérdida por vencimiento evitada"],
        ["OE3", "ABC + antigüedad", None, None, "Recuperación de stock sin rotación"],
        ["OE4", "SLP", None, r4["perdida_evitada"], "Pérdida por daño evitada"],
        ["OE5", "Codificación + conteos ABC", None, None, "Reducción de faltantes"],
    ], columns=["Objetivo", "Herramienta", "inversion", "beneficio", "Concepto del beneficio"])
    t["B/C"] = t.apply(lambda r: r.beneficio / r.inversion if pd.notna(r.inversion) and pd.notna(r.beneficio) else None,
                       axis=1)
    return t


# ----------------------------------------------------------------------------
# Por objetivo
# ----------------------------------------------------------------------------
def eri_semanal(clases=("A", "B", "C")) -> pd.DataFrame:
    c = cargar()["o5_conteos"]
    c = c[c["clase"].isin(list(clases))]
    # solo conteos ejecutados (los programados sin ejecutar quedan vacíos)
    g = c.groupby("semana").agg(contados=("coincide", "count"), coinciden=("coincide", "sum")).reset_index()
    g["eri"] = g["coinciden"] / g["contados"]
    return g


def eri_por_clase(semana_fin: int = 26, ventana: int = 4) -> pd.DataFrame:
    """As-Is = conteo base; To-Be = las últimas `ventana` semanas hasta `semana_fin` (por defecto 23 a 26, como el Excel)."""
    d = cargar()
    base = d["o5_base"].assign(eri=lambda x: x["coinciden"] / x["contados"], periodo="As-Is")
    c = d["o5_conteos"]
    fin = c[(c["semana"] > semana_fin - ventana) & (c["semana"] <= semana_fin)].groupby("clase")["coincide"].agg(["count", "sum"]).reset_index()
    fin = fin.rename(columns={"count": "contados", "sum": "coinciden"})
    fin["eri"] = fin["coinciden"] / fin["contados"]
    fin["periodo"] = "To-Be"
    return pd.concat([base, fin], ignore_index=True)[["clase", "periodo", "contados", "coinciden", "eri"]]


def antiguedad_buckets() -> pd.DataFrame:
    o3 = cargar()["o3"]
    tramos = pd.cut(o3["dias_sin_mov"], [-1, 30, 60, 90, 10_000],
                    labels=["0–30 días", "31–60 días", "61–90 días", "> 90 días"])
    return o3.assign(tramo=tramos)


def productos_sin_rotacion() -> pd.DataFrame:
    d = cargar()
    t = d["o3"].merge(d["o3_estr"], on="codigo", how="left")
    t = t[t["dias_sin_mov"] > 90].sort_values("dias_sin_mov", ascending=False)
    return t[["codigo", "producto", "clase_abc", "dias_sin_mov", "valor", "estrategia"]]


# ----------------------------------------------------------------------------
# Indicadores operativos (datos simulados)
# ----------------------------------------------------------------------------
def oee_logistico(dias: int = 30) -> dict:
    """
    OEE adaptado al almacén (el recurso es la cuadrilla de picking):
      Disponibilidad = horas productivas / horas disponibles
      Rendimiento    = líneas por hora productiva / estándar
      Calidad        = líneas sin error / líneas preparadas
    """
    p = cargar()["sim_prod"]
    p = p[p["fecha"] > FECHA_CORTE - pd.Timedelta(days=dias)].copy()
    p["disponibilidad"] = p["horas_productivas"] / p["horas_disponibles"]
    p["rendimiento"] = p["lineas_preparadas"] / p["horas_productivas"] / p["estandar_lineas_hora"]
    p["calidad"] = 1 - p["lineas_con_error"] / p["lineas_preparadas"]
    p["oee"] = p["disponibilidad"] * p["rendimiento"] * p["calidad"]
    tot = {
        "disponibilidad": p["horas_productivas"].sum() / p["horas_disponibles"].sum(),
        "rendimiento": p["lineas_preparadas"].sum() / p["horas_productivas"].sum() / p["estandar_lineas_hora"].iloc[0],
        "calidad": 1 - p["lineas_con_error"].sum() / p["lineas_preparadas"].sum(),
    }
    tot["oee"] = tot["disponibilidad"] * tot["rendimiento"] * tot["calidad"]
    return {"resumen": tot, "diario": p}


def fill_rate(dias: int = 30) -> float:
    s = cargar()["sim_stock"]
    s = s[s["fecha"] > FECHA_CORTE - pd.Timedelta(days=dias)]
    return s["atendida"].sum() / s["demanda"].sum()


def semaforo_kanban() -> pd.DataFrame:
    d = cargar()
    s = d["sim_stock"]
    hoy = s[s["fecha"] == s["fecha"].max()].copy()
    o1 = d["o1"].set_index("sku")
    plural = {"bolsa": "bolsas", "unidad": "und", "rollo": "rollos"}
    unidad = hoy["sku"].map(o1["unidad"]).map(lambda u: plural.get(u, u))
    hoy["cobertura_dias"] = hoy["stock_cierre"] / hoy["sku"].map(o1["demanda_diaria"])
    hoy["estado"] = hoy.apply(lambda r: "Rojo" if r.stock_cierre <= r.ss
                              else "Amarillo" if r.stock_cierre <= r.rop else "Verde", axis=1)
    q = hoy["sku"].map(o1["lote_q"])
    hoy["accion"] = [
        "No pedir" if e == "Verde"
        else (f"Pedido de {qq:.0f} {u} en tránsito" if tr > 0 else f"Emitir orden por {qq:.0f} {u}") if e == "Amarillo"
        else "Urgente: confirmar llegada"
        for e, qq, u, tr in zip(hoy["estado"], q, unidad, hoy["en_transito"])]
    return hoy[["sku", "producto", "stock_cierre", "ss", "rop", "en_transito", "cobertura_dias", "estado", "accion"]]


def lotes_fefo(familia: str | None = None) -> pd.DataFrame:
    l = cargar()["sim_lotes"].copy()
    if familia and familia != "Todas":
        l = l[l["familia"] == familia]
    l["estado"] = pd.cut(l["dias_para_vencer"], [-10_000, 0, 30, 90, 10_000],
                         labels=["Vencido", "Rojo", "Ámbar", "Verde"]).astype(str)
    return l.sort_values("dias_para_vencer")


def conteos_semana(semana: int) -> pd.DataFrame:
    c = cargar()["o5_conteos"]
    return c[c["semana"] == semana]
