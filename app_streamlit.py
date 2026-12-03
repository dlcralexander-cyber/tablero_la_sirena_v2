
"""
Tablero de gestión de inventarios · Corporación La Sirena S.A.C. (CD Lurín) · versión 2
Situación actual (As-Is) vs propuesta (To-Be) del objetivo general, los 5 objetivos
específicos y el flujo de caja del proyecto.

Ejecutar:  python -m streamlit run app_streamlit.py
"""
import base64
import io
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from nucleo import finanzas, kanban, kpis

ASSETS = Path(__file__).parent / "assets"
_icono = ASSETS / "icono.png"
st.set_page_config(page_title="Tablero La Sirena · Gestión de inventarios", layout="wide",
                   page_icon=str(_icono) if _icono.exists() else None, initial_sidebar_state="collapsed")


def logo_html():
    """Logo de la empresa en base64 (si falta el archivo, el encabezado sale sin logo)."""
    f = ASSETS / "logo.png"
    if not f.exists():
        return ""
    b64 = base64.b64encode(f.read_bytes()).decode()
    return f'<div class="logo"><img src="data:image/png;base64,{b64}" alt="Corporación La Sirena"></div>'


# ----------------------------------------------------------------------------
# Paleta (colores de la empresa) y estilos
# ----------------------------------------------------------------------------
AZUL, OSCURO, AMARILLO = "#0C66B1", "#083D6B", "#FEC800"
ASIS, TOBE = "#9AA6B2", AZUL                    # As-Is gris, To-Be azul en todos los gráficos
VERDE, AMBAR, ROJO = "#2E7D32", "#E09100", "#C62828"
TX, GR, LINEA = "#14202B", "#566673", "#D6DEE4"
SEM = {"verde": VERDE, "amarillo": AMBAR, "rojo": ROJO}
SEM_TXT = {"verde": "Cumple", "amarillo": "En alerta", "rojo": "No cumple"}

st.markdown(f"""
<style>
  [data-testid="stSidebar"], [data-testid="collapsedControl"] {{display:none}}
  header[data-testid="stHeader"] {{background: transparent; height: 0}}
  .block-container {{padding-top: 1rem; padding-bottom: 3rem; max-width: 1280px}}
  html, body, [class*="css"] {{font-size: 15px}}
  .cab {{background:{AZUL}; color:white; border-radius:12px; padding:18px 24px 16px; margin-bottom:6px;
        border-bottom:6px solid {AMARILLO}; display:flex; justify-content:space-between; align-items:flex-end;
        flex-wrap:wrap; gap:8px 24px}}
  .cab h1 {{color:white; font-size:1.7rem; margin:0; padding:0; font-weight:700; line-height:1.2}}
  .cab p {{margin:4px 0 0; opacity:.92; font-size:.95rem}}
  .cab .der {{font-size:.85rem; opacity:.9; text-align:right}}
  .cab .izq {{display:flex; align-items:center; gap:18px; flex:1 1 420px; min-width:0}}
  .cab .der {{flex:0 0 auto}}
  .cab .logo {{background:white; border-radius:10px; padding:8px 12px; flex:none; line-height:0}}
  .cab .logo img {{height:52px; width:auto}}
  @media (max-width: 640px) {{ .cab .logo img {{height:38px}} .cab .izq {{flex-direction:column; align-items:flex-start; gap:10px}} .cab .der {{text-align:left}} }}
  div[role="tablist"] {{gap:6px; flex-wrap:wrap; position:sticky; top:0; z-index:50;
        background:#F3F6FA; padding:8px 0 10px; border-bottom:1px solid {LINEA}}}
  div[data-testid="stTab"] {{border-radius:8px; padding:8px 14px !important; height:auto;
        background:white; border:1px solid {LINEA}}}
  div[data-testid="stTab"] p {{font-size:.92rem !important; font-weight:600; color:{TX}}}
  div[data-testid="stTab"][aria-selected="true"] {{background:{AZUL}; border-color:{AZUL}}}
  div[data-testid="stTab"][aria-selected="true"] p {{color:white}}
  div[data-testid="stTab"]:hover {{border-color:{AZUL}}}
  .card {{background:white; border:1px solid {LINEA}; border-radius:10px; padding:14px 16px; height:100%}}
  .card .t4 {{font-size:1.02rem; font-weight:700; margin:0 0 3px; color:{TX}; line-height:1.3}}
  .et {{font-size:.74rem; text-transform:uppercase; letter-spacing:.05em; color:{GR}; font-weight:600}}
  .va {{font-size:1.65rem; font-weight:700; color:{TX}; line-height:1.15; margin-top:2px}}
  .sub {{font-size:.85rem; color:{GR}; margin-top:2px}}
  .pill {{display:inline-block; font-size:.75rem; font-weight:700; padding:2px 10px; border-radius:99px;
          color:white; margin-top:6px}}
  .oe {{display:flex; gap:14px; align-items:center}}
  .oe svg {{flex:none; width:58px; height:58px}}
  .titulo {{display:flex; gap:16px; align-items:center; margin:6px 0 4px}}
  .titulo svg {{flex:none; width:64px; height:64px}}
  .titulo .t2 {{margin:0; font-size:1.45rem; font-weight:700; color:{OSCURO}; line-height:1.25}}
  .titulo .t3 {{margin:3px 0 0; color:{GR}; font-size:.95rem}}
  .ficha {{background:white; border:1px solid {LINEA}; border-left:4px solid {AZUL}; border-radius:8px;
           padding:10px 14px; height:100%}}
  .ficha .va2 {{font-size:.98rem; margin-top:3px; color:{TX}}}
  .leer {{background:#EAF2FB; border-left:4px solid {AZUL}; border-radius:6px; padding:9px 13px;
          font-size:.9rem; color:{TX}; margin:-6px 0 14px}}
  .leer b {{color:{OSCURO}}}
  .recs {{background:white; border:1px solid {LINEA}; border-radius:10px; padding:12px 18px 6px}}
  .recs h3 {{font-size:1.1rem; margin:0 0 6px; color:{OSCURO}}}
  .recs ol {{margin:0 0 8px; padding-left:20px}}
  .recs li {{margin-bottom:7px}}
  .sec {{font-size:1.15rem; font-weight:700; color:{OSCURO}; margin:18px 0 6px}}
  .nota {{font-size:.8rem; color:{GR}}}
  .veredicto {{border-radius:10px; padding:14px 18px; color:white; font-size:1.05rem}}
  .veredicto b {{font-size:1.25rem}}
  @media (max-width: 640px) {{ .va {{font-size:1.35rem}} .cab h1 {{font-size:1.3rem}} }}
</style>
""", unsafe_allow_html=True)

PLURAL = {"bolsa": "bolsas", "unidad": "und", "rollo": "rollos"}
CONFIG = {"displaylogo": False, "responsive": True,
          "modeBarButtonsToRemove": ["lasso2d", "select2d", "zoomIn2d", "zoomOut2d", "autoScale2d"]}

ICON = {
    "general": f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="10" width="52" height="44" rx="6"/><path d="M14 44l10-12 9 7 15-17"/><circle cx="48" cy="22" r="3" fill="{AMARILLO}" stroke="{AMARILLO}"/></svg>',
    1: f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="8" width="52" height="48" rx="5"/><rect x="12" y="16" width="9" height="12" fill="{VERDE}" stroke="{VERDE}"/><rect x="24" y="16" width="9" height="12" fill="{VERDE}" stroke="{VERDE}"/><rect x="36" y="16" width="9" height="12" fill="{AMARILLO}" stroke="{AMBAR}"/><rect x="48" y="16" width="4" height="12" stroke="{ROJO}"/><rect x="12" y="34" width="9" height="12" fill="{VERDE}" stroke="{VERDE}"/><rect x="24" y="34" width="9" height="12"/><rect x="36" y="34" width="9" height="12"/></svg>',
    2: f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="12" width="34" height="40" rx="4"/><path d="M8 22h34M17 8v8M33 8v8"/><rect x="38" y="30" width="20" height="20" rx="2" fill="white"/><path d="M42 34h5v5h-5zM50 42h4v4h-4zM42 44h4M50 34h4"/></svg>',
    3: f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M8 54h48"/><rect x="12" y="14" width="10" height="40" fill="{AZUL}"/><rect x="27" y="30" width="10" height="24" fill="#7FB2DD" stroke="#7FB2DD"/><rect x="42" y="42" width="10" height="12" fill="#C9DDF0" stroke="#C9DDF0"/><circle cx="47" cy="20" r="9" stroke="{ROJO}"/><path d="M47 15v5l3 3" stroke="{ROJO}"/></svg>',
    4: f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="8" width="52" height="48" rx="4"/><path d="M6 26h52M26 8v48"/><rect x="10" y="12" width="12" height="10" fill="#C9DDF0" stroke="#C9DDF0"/><rect x="30" y="30" width="24" height="22" fill="#C9DDF0" stroke="#C9DDF0"/><path d="M14 40h6m-3-3l3 3-3 3" stroke="{AMBAR}"/></svg>',
    5: f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><rect x="12" y="8" width="40" height="50" rx="4"/><path d="M24 8v6h16V8"/><path d="M20 26h4M20 36h4M20 46h4M30 26h14M30 36h14M30 46h10"/><path d="M40 46l3 3 7-8" stroke="{VERDE}"/></svg>',
    "caja": f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M8 52h48"/><rect x="12" y="34" width="8" height="18" fill="{ROJO}" stroke="{ROJO}"/><rect x="24" y="30" width="8" height="22" fill="#7FB2DD" stroke="#7FB2DD"/><rect x="36" y="22" width="8" height="30" fill="{AZUL}"/><rect x="48" y="14" width="8" height="38" fill="{AZUL}"/><path d="M10 26l14-8 12 4 18-12" stroke="{AMARILLO}"/></svg>',
    "ope": f'<svg viewBox="0 0 64 64" fill="none" stroke="{AZUL}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><circle cx="32" cy="34" r="22"/><path d="M32 34l12-10"/><path d="M14 34h4M46 34h4M32 16v4" /><circle cx="32" cy="34" r="3" fill="{AZUL}"/></svg>',
}


# ----------------------------------------------------------------------------
# Utilidades de formato y componentes
# ----------------------------------------------------------------------------
def n0(v):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:,.0f}"


def pc(v, d=1):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v * 100:.{d}f} %"


def fbc(v):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.2f}"


def pill(estado, texto=None):
    return f'<span class="pill" style="background:{SEM[estado]}">{texto or SEM_TXT[estado]}</span>'


def kpi(col, etiqueta, valor, sub="", estado=None, texto_estado=None):
    col.markdown(f'<div class="card"><div class="et">{etiqueta}</div><div class="va">{valor}</div>'
                 f'<div class="sub">{sub}</div>{pill(estado, texto_estado) if estado else ""}</div>',
                 unsafe_allow_html=True)


def leer(texto):
    if not st.session_state.get("ver_ayuda", False):
        return
    st.markdown(f'<div class="leer"><b>Cómo leer este gráfico.</b> {texto}</div>', unsafe_allow_html=True)


def recomendaciones(items, titulo="Recomendaciones"):
    lis = "".join(f"<li>{i}</li>" for i in items)
    with st.expander(f"{titulo} ({len(items)})"):
        st.markdown(f'<div class="recs" style="border:none;padding:0"><ol>{lis}</ol></div>', unsafe_allow_html=True)


def seccion(texto):
    st.markdown(f'<div class="sec">{texto}</div>', unsafe_allow_html=True)


def _color_traza(tr):
    for attr in ("line", "marker"):
        obj = getattr(tr, attr, None)
        c = getattr(obj, "color", None) if obj is not None else None
        if isinstance(c, str):
            return c
    return GR


def grafico(fig):
    items = (fig.layout.meta or {}).get("leyenda") if isinstance(fig.layout.meta, dict) else None
    if not items and fig.layout.showlegend is not False:
        items = [(_color_traza(tr), tr.name) for tr in fig.data
                 if tr.name and tr.showlegend is not False and tr.type in ("bar", "scatter")]
        if items:
            fig.update_layout(showlegend=False, margin=dict(t=52))
    st.plotly_chart(fig, width="stretch", config=CONFIG, theme=None)
    if items:
        html = "".join(f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:18px">'
                       f'<span style="width:14px;height:14px;border-radius:3px;background:{c};display:inline-block">'
                       f'</span>{t}</span>' for c, t in items)
        st.markdown(f'<div style="font-size:.9rem;margin:-8px 0 12px 4px;color:{TX}">{html}</div>',
                    unsafe_allow_html=True)


def leyenda_html(fig, items):
    """Leyenda debajo del gráfico (no se encoge en gráficos de barras horizontales)."""
    fig.update_layout(showlegend=False, meta={"leyenda": items}, margin=dict(t=52))
    return fig


def estilo(fig, titulo, alto=380, leyenda=True, margen_izq=60):
    fig.update_layout(
        title=dict(text=f"<b>{titulo}</b>", x=0, xanchor="left", font=dict(size=17, color=TX)),
        height=alto, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", size=14, color=TX),
        margin=dict(l=margen_izq, r=24, t=70 if leyenda else 52, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    font=dict(size=13), traceorder="normal",
                    bgcolor="rgba(0,0,0,0)") if leyenda else None,
        showlegend=leyenda, hoverlabel=dict(font_size=14),
    )
    fig.update_xaxes(gridcolor="#EEF2F5", linecolor="#9AA6B2", tickfont=dict(size=13), title_font=dict(size=13))
    fig.update_yaxes(gridcolor="#EEF2F5", linecolor="#9AA6B2", tickfont=dict(size=13), title_font=dict(size=13),
                     zerolinecolor="#9AA6B2")
    return fig


def estado_valor(valor, verde, amarillo, menor_es_mejor=True):
    if menor_es_mejor:
        return "verde" if valor <= verde else "amarillo" if valor <= amarillo else "rojo"
    return "verde" if valor >= verde else "amarillo" if valor >= amarillo else "rojo"


# ----------------------------------------------------------------------------
# Estado editable (valores por defecto = Excel del proyecto)
# ----------------------------------------------------------------------------
d = kpis.cargar()
O1 = d["o1"]
KANBAN_SKUS = O1[O1["politica"] == "Kanban"]["sku"].tolist()
CAMPOS_SKU = {"lead_time_dias": "Tiempo de entrega (días)", "demanda_diaria": "Demanda diaria (und)",
              "sigma_diaria": "Desviación diaria σ (und)", "und_contenedor": "Unidades por contenedor",
              "costo_unitario": "Costo unitario (S/)"}

# Umbrales del semáforo operativo (hoja SEMAFORO): verde, amarillo
UMBRAL = {"vejez": (0.05, 0.10), 1: (30.0, 45.0), 2: (0.011, 0.02), 3: (0.05, 0.10), 4: (0.011, 0.02),
          5: (0.97, 0.92)}

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
# Periodos que se pueden comparar en el OE2: (meses de 2025 para el As-Is, meses de 2026 para el To-Be)
O2_PERIODOS = {"Como el Excel: año 2025 vs 2.º semestre 2026": (range(12), range(6, 12)),
               "Año completo (2025 vs 2026)": (range(12), range(12)),
               "1.er semestre (2025 vs 2026)": (range(6), range(6)),
               "2.º semestre (2025 vs 2026)": (range(6, 12), range(6, 12)),
               **{f"Solo {m} (2025 vs 2026)": ([i], [i]) for i, m in enumerate(MESES)}}
FEFO_INI, FEFO_FIN = 37.0, 98.0          # % de despachos conformes FEFO: antes y con el sistema (Excel)
FAMILIAS = sorted(d["o4"]["familia"].unique())
RIESGOS = [r for r in ["Alto", "Medio", "Bajo"] if r in set(d["o4"]["riesgo_dano"])]
_o3 = d["o3"]
_o3_asis0 = _o3.loc[_o3["dias_sin_mov"] > 90, "valor"].sum() / _o3["valor"].sum()
O3_RECUP0 = round((1 - d["o3_res"]["pct_sin_rotacion_tobe"] / _o3_asis0) * 100, 1)   # % que lleva al 5 % del Excel

DEF = {"o1_ns": 95.0, "o1_s": 120.0, "o1_h": 26.0,
       "o2_meta": 1.10, "o2_inv": float(d["o2_res"]["inversion"]), "o2_ben": float(d["o2_res"]["perdida_evitada"]),
       "o2_fefo": FEFO_FIN, "o2_periodo": next(iter(O2_PERIODOS)),
       "o3_umbral": 90, "o3_meta": 5.0, "o3_recup": O3_RECUP0, "o3_clases": ["A", "B", "C"],
       "o4_a": 80, "o4_b": 95, "o4_reub": 100, "o4_fam": FAMILIAS, "o4_riesgo": RIESGOS,
       "o5_meta": 97.0, "o5_semana": 26, "o5_clases": ["A", "B", "C"],
       "fc_kanban_auto": True, "fc_kanban_manual": 30016.92, "fc_sens": 100}
for sku in KANBAN_SKUS:
    fila = O1.set_index("sku").loc[sku]
    for c in CAMPOS_SKU:
        DEF[f"o1_{sku}_{c}"] = float(fila[c])
S0 = finanzas.SUPUESTOS_BASE
for k in ["inv_oe1", "inv_oe2", "inv_oe3", "inv_oe4", "inv_oe5", "pct_contingencia", "usd_por_sol", "costo_op",
          "depreciacion", "ir", "rf", "beta", "prima", "riesgo_pais"]:
    DEF[f"fc_{k}"] = float(S0[k])
DEF["fc_contingencia"] = bool(S0["contingencia"])
for i in range(5):
    DEF[f"fc_aprov_{i}"] = float(S0["aprov"][i])
    DEF[f"fc_adic_{i}"] = float(S0["adicionales"][i])

for k, v in DEF.items():
    st.session_state.setdefault(k, list(v) if isinstance(v, list) else v)


def restaurar(prefijo=""):
    for k, v in DEF.items():
        if k.startswith(prefijo):
            st.session_state[k] = list(v) if isinstance(v, list) else v


def cambiados(prefijo):
    """True si algún supuesto del objetivo es distinto del valor del Excel."""
    return any(st.session_state[k] != v for k, v in DEF.items() if k.startswith(prefijo))


def boton_restaurar(prefijo, clave):
    st.button("Restaurar valores del Excel", key=f"rst_{clave}", on_click=restaurar, args=(prefijo,))


ss = st.session_state

# ----------------------------------------------------------------------------
# Cálculos (todo se recalcula con los valores editables)
# ----------------------------------------------------------------------------
skus = O1.copy()
for sku in KANBAN_SKUS:
    for c in CAMPOS_SKU:
        skus.loc[skus["sku"] == sku, c] = ss[f"o1_{sku}_{c}"]
o1_tab, o1 = kanban.calcular(skus, ss["o1_ns"], ss["o1_s"], ss["o1_h"])

r2, r3, r4, r5 = d["o2_res"], d["o3_res"], d["o4_res"], d["o5_res"]


def interpolar(asis, tobe_excel, f):
    """Escenario: f = 1 da el To-Be del Excel; f = 0 deja la situación actual."""
    return np.clip(np.asarray(asis) - (np.asarray(asis) - np.asarray(tobe_excel)) * f, 0, None)


# OE2: cumplimiento FEFO alcanzado y periodo comparado
f2 = (ss["o2_fefo"] - FEFO_INI) / (FEFO_FIN - FEFO_INI)
m2, pr2 = d["mensual"], d["o2_proy"]
idx25 = (m2["vencido"] / m2["inventario_total"]).to_numpy()
idx26 = interpolar(idx25, pr2["indice_vencido"].to_numpy(), f2)
o2_meses_asis, o2_meses_tobe = (list(x) for x in O2_PERIODOS[ss["o2_periodo"]])
o2_asis, o2_tobe = float(idx25[o2_meses_asis].mean()), float(idx26[o2_meses_tobe].mean())
venc_dic26 = float(interpolar(m2["vencido"].iloc[-1], pr2["vencido"].iloc[-1], f2))

# OE3 con umbral, clases y % recuperado editables (muestra de 5 productos)
o3_clases = ss["o3_clases"] or ["A", "B", "C"]
o3_df = d["o3"].merge(d["o3_estr"], on="codigo", how="left")
o3_df = o3_df[o3_df["clase_abc"].isin(o3_clases)]
o3_total = o3_df["valor"].sum()
o3_sin = o3_df.loc[o3_df["dias_sin_mov"] > ss["o3_umbral"], "valor"].sum()
o3_asis = o3_sin / o3_total if o3_total else 0.0
o3_tobe = o3_asis * (1 - ss["o3_recup"] / 100)
f3 = ss["o3_recup"] / O3_RECUP0

# OE4: % de SKU de riesgo alto reubicados
f4 = ss["o4_reub"] / 100
o4_asis = r4["indice_asis"]
o4_tobe = float(interpolar(o4_asis, r4["indice_tobe"], f4))
o4_danado_tobe = float(interpolar(d["base"]["danado"], r4["valor_danado_tobe"], f4))
o4_perdida = r4["perdida_evitada"] * f4
lay = d["o4_layout"].set_index("indicador").copy()
lay_riesgo_tobe = float(interpolar(lay.iloc[0, 0], lay.iloc[0, 1], f4))

# OE5: semana evaluada y clases
o5_clases = ss["o5_clases"] or ["A", "B", "C"]
o5_sem = int(ss["o5_semana"])
_c5 = d["o5_conteos"].dropna(subset=["coincide"])
_c5 = _c5[_c5["clase"].isin(o5_clases)]
_win5 = _c5[(_c5["semana"] > o5_sem - 4) & (_c5["semana"] <= o5_sem)]
_b5 = d["o5_base"][d["o5_base"]["clase"].isin(o5_clases)]
o5_asis = _b5["coinciden"].sum() / _b5["contados"].sum()
o5_tobe = _win5["coincide"].mean() if len(_win5) else float("nan")

gen = kpis.general(f2, f3, f4)

# OE4 con cortes P-Q editables
o4_df = d["o4"].sort_values("consumo_anual", ascending=False).reset_index(drop=True)
o4_df["pct_acum"] = o4_df["consumo_anual"].cumsum() / o4_df["consumo_anual"].sum()
a_corte, b_corte = ss["o4_a"] / 100, max(ss["o4_b"], ss["o4_a"] + 1) / 100
o4_df["clase"] = o4_df["pct_acum"].apply(lambda p: "A" if p <= a_corte + 1e-9 else "B" if p <= b_corte + 1e-9 else "C")

# Flujo de caja
sup = dict(S0)
for k in ["inv_oe1", "inv_oe2", "inv_oe3", "inv_oe4", "inv_oe5", "pct_contingencia", "usd_por_sol", "costo_op",
          "depreciacion", "ir", "rf", "beta", "prima", "riesgo_pais"]:
    sup[k] = ss[f"fc_{k}"]
sup["contingencia"] = ss["fc_contingencia"]
sup["aprov"] = [ss[f"fc_aprov_{i}"] for i in range(5)]
sup["adicionales"] = [ss[f"fc_adic_{i}"] for i in range(5)]
ahorro_k = o1["ahorro_mantener"] if ss["fc_kanban_auto"] else ss["fc_kanban_manual"]
fc = finanzas.calcular(sup, ahorro_k, ss["fc_sens"] / 100)
fc_est, fc_gen = finanzas.semaforo(fc)

# Cuadro de objetivos (con lo editable)
OBJ = [
    dict(n=1, ind="Días de inventario (SKU estrella)", asis=o1["dias_asis"], tobe=o1["dias_tobe"],
         fmt=lambda v: f"{v:.1f} días", menor=True),
    dict(n=2, ind="Índice de inventario vencido", asis=o2_asis, tobe=o2_tobe,
         fmt=lambda v: pc(v, 2), menor=True),
    dict(n=3, ind="% de inventario sin rotación", asis=o3_asis, tobe=o3_tobe, fmt=lambda v: pc(v, 1), menor=True),
    dict(n=4, ind="Índice de mercadería dañada", asis=o4_asis, tobe=o4_tobe,
         fmt=lambda v: pc(v, 2), menor=True),
    dict(n=5, ind="Exactitud del registro de inventario (ERI)", asis=o5_asis, tobe=o5_tobe,
         fmt=lambda v: pc(v, 1), menor=False),
]
UMBRAL[2] = (ss["o2_meta"] / 100, max(UMBRAL[2][1], ss["o2_meta"] / 100))
UMBRAL[5] = (ss["o5_meta"] / 100, min(UMBRAL[5][1], ss["o5_meta"] / 100))
UMBRAL[3] = (ss["o3_meta"] / 100, max(UMBRAL[3][1], ss["o3_meta"] / 100))
for o in OBJ:
    o["escenario"] = cambiados(f"o{o['n']}_")
for o in OBJ:
    v, a = UMBRAL[o["n"]]
    o["estado_asis"] = estado_valor(o["asis"], v, a, o["menor"])
    o["estado"] = estado_valor(o["tobe"], v, a, o["menor"])
    o["mejora"] = (o["asis"] - o["tobe"]) / o["asis"] if o["menor"] else (o["tobe"] - o["asis"]) / o["asis"]
vejez_estado = estado_valor(gen.vejez_tobe, *UMBRAL["vejez"])


# ----------------------------------------------------------------------------
# Exportación a Excel
# ----------------------------------------------------------------------------
def excel_resumen() -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame([[f"OE{o['n']}", kpis.OBJETIVOS[o["n"]]["corto"], o["ind"], o["fmt"](o["asis"]),
                       o["fmt"](o["tobe"]), f"{o['mejora']:.1%}", SEM_TXT[o["estado"]]] for o in OBJ],
                     columns=["Objetivo", "Herramienta", "Indicador", "As-Is", "To-Be", "Mejora", "Estado To-Be"]
                     ).to_excel(w, sheet_name="Objetivos", index=False)
        fc.tabla.round(2).to_excel(w, sheet_name="Flujo de caja (USD)")
        pd.DataFrame({"Indicador": ["Inversión (USD)", "COK", "VAN (USD)", "TIR", "B/C", "PRC (años)"],
                      "Valor": [round(fc.inversion, 2), round(fc.cok, 4), round(fc.van, 2),
                                round(fc.tir, 4) if fc.tir is not None else None, round(fc.bc, 3),
                                round(fc.prc, 2) if fc.prc else None]}).to_excel(w, sheet_name="Indicadores", index=False)
        o1_tab.to_excel(w, sheet_name="OE1 parámetros", index=False)
    return buf.getvalue()


# ----------------------------------------------------------------------------
# Encabezado
# ----------------------------------------------------------------------------
st.markdown(f"""
<div class="cab">
  <div class="izq">{logo_html()}<div><h1>Tablero de gestión de inventarios</h1>
  <p>Corporación La Sirena S.A.C. · Centro de distribución Lurín · Situación actual (As-Is) vs propuesta (To-Be)</p></div></div>
  <div class="der">Gestión Estratégica de Operaciones 2026-2 · Equipo 8<br>Fuente: Excel del proyecto final</div>
</div>""", unsafe_allow_html=True)

c1, c0, c2, c3 = st.columns([2.2, 1.1, 1.1, 1.1])
c0.toggle("Mostrar ayudas", key="ver_ayuda", help="Muestra debajo de cada gráfico el recuadro «Cómo leer este gráfico»")
with c1.expander("Cómo usar este tablero"):
    st.markdown(
        "- Cada **pestaña** es una parte del proyecto: el resumen, los 5 objetivos, el flujo de caja y los "
        "indicadores operativos.\n"
        "- En todos los gráficos, el **gris es la situación actual (As-Is)** y el **azul es la propuesta (To-Be)**. "
        "La línea roja punteada es la **meta**.\n"
        "- Los colores de estado son los del semáforo del proyecto: **verde = cumple**, **ámbar = en alerta**, "
        "**rojo = no cumple**.\n"
        "- Activa **Mostrar ayudas** para ver debajo de cada gráfico el recuadro **Cómo leer este gráfico**. "
        "Las **recomendaciones** están al final de cada pestaña; haz clic para abrirlas.\n"
        "- Arriba de cada objetivo están los **segmentadores**. Con los valores iniciales ves las cifras del Excel; "
        "si los mueves, el To-Be pasa a ser un **escenario simulado** y se actualizan el semáforo, el resumen general "
        "y el Excel descargable.\n"
        "- En **Ajustar supuestos** puedes cambiar un dato y todo se recalcula al instante, incluido el flujo de "
        "caja. El botón **Restaurar valores del Excel** vuelve a los datos originales.\n"
        "- Los cambios duran mientras la página esté abierta; al recargarla vuelven los valores del Excel.")
c2.button("Restaurar todo", on_click=restaurar, width="stretch",
          help="Vuelve todos los supuestos a los valores del Excel del proyecto")
c3.download_button("Descargar resumen (Excel)", excel_resumen(), file_name="Resumen_tablero_La_Sirena.xlsx",
                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                   width="stretch")

TABS = st.tabs(["Resumen general", "OE1 · Kanban", "OE2 · FEFO", "OE3 · ABC y antigüedad", "OE4 · Distribución SLP",
                "OE5 · Exactitud (ERI)", "Flujo de caja", "Indicadores operativos"])


def titulo(icono, texto, sub):
    st.markdown(f'<div class="titulo">{ICON[icono]}<div><div class="t2">{texto}</div><div class="t3">{sub}</div></div></div>',
                unsafe_allow_html=True)


def encabezado_oe(n):
    o = kpis.OBJETIVOS[n]
    titulo(n, f"Objetivo específico {n}: {o['nombre']}", o["enunciado"])
    a, b, c = st.columns(3)
    for col, et, va in [(a, "Motivo (causa principal)", o["motivo"]), (b, "Herramienta", o["corto"]),
                        (c, "Indicador", f"{o['indicador']}<br><span class='nota'>{o['formula']}</span>")]:
        col.markdown(f"<div class='ficha'><div class='et'>{et}</div><div class='va2'>{va}</div></div>",
                     unsafe_allow_html=True)
    st.write("")


def fila_kpis(o, meta_txt, extra=None):
    cols = st.columns(4)
    kpi(cols[0], "As-Is (situación actual)", o["fmt"](o["asis"]), "Antes de la mejora", o["estado_asis"])
    kpi(cols[1], "To-Be (propuesta)", o["fmt"](o["tobe"]),
        "Escenario simulado con los segmentadores" if o["escenario"] else "Con la herramienta (valor del Excel)",
        o["estado"])
    signo = "menos" if o["menor"] else "más"
    kpi(cols[2], "Mejora", f"{o['mejora']:.0%}", f"{signo} que la situación actual")
    kpi(cols[3], "Meta / referencia", meta_txt, extra or "")


def panel(n, texto):
    """Recuadro de segmentadores, siempre visible arriba de cada objetivo."""
    caja = st.container(border=True)
    caja.markdown(f"<div class='et' style='font-size:.8rem'>Segmentadores · <span style='text-transform:none;"
                  f"letter-spacing:0;font-weight:400'>{texto}</span></div>", unsafe_allow_html=True)
    return caja


def barras_asis_tobe(cats, asis, tobe, fmt, titulo_g, eje, meta=None, meta_txt="Meta", alto=360, horizontal=False):
    fig = go.Figure()
    for nombre, vals, color in [("As-Is (actual)", asis, ASIS), ("To-Be (propuesta)", tobe, TOBE)]:
        kw = dict(y=cats, x=vals, orientation="h") if horizontal else dict(x=cats, y=vals)
        fig.add_bar(name=nombre, marker_color=color, text=[fmt(v) for v in vals], textposition="outside",
                    textfont=dict(size=13), cliponaxis=False, **kw)
    if meta is not None:
        if horizontal:
            fig.add_vline(x=meta, line_dash="dash", line_color=ROJO, line_width=2,
                          annotation_text=f"{meta_txt}: {fmt(meta)}", annotation_font_color=ROJO)
        else:
            fig.add_hline(y=meta, line_dash="dash", line_color=ROJO, line_width=2,
                          annotation_text=f"{meta_txt}: {fmt(meta)}", annotation_position="top right",
                          annotation_font_color=ROJO)
    fig.update_layout(barmode="group", bargap=0.3)
    estilo(fig, titulo_g, alto, margen_izq=170 if horizontal else 60)
    if horizontal:
        fig.update_xaxes(title=eje, rangemode="tozero")
        fig.update_yaxes(autorange="reversed")
    else:
        fig.update_yaxes(title=eje, rangemode="tozero")
    return leyenda_html(fig, [(ASIS, "As-Is (situación actual)"), (TOBE, "To-Be (propuesta)")])


# ============================================================================
# 0. RESUMEN GENERAL
# ============================================================================
with TABS[0]:
    titulo("general", "Resumen general del proyecto", kpis.OBJETIVO_GENERAL)
    activos = [f"OE{o['n']}" for o in OBJ if o["escenario"]] + (["Flujo de caja"] if cambiados("fc_") else [])
    if activos:
        st.info(f"Estás viendo un **escenario simulado**: cambiaste supuestos en {', '.join(activos)}. "
                "Pulsa **Restaurar todo** para volver a las cifras del Excel.")
    cols = st.columns(4)
    kpi(cols[0], "Índice de vejez As-Is", pc(gen.vejez_asis), f"S/ {n0(gen.riesgo_asis)} en riesgo",
        estado_valor(gen.vejez_asis, *UMBRAL["vejez"]))
    kpi(cols[1], "Índice de vejez To-Be", pc(gen.vejez_tobe), f"S/ {n0(gen.riesgo_tobe)} en riesgo", vejez_estado)
    kpi(cols[2], "Meta del proyecto", pc(gen.meta_vejez), "Objetivo general")
    kpi(cols[3], "Inventario recuperado", f"S/ {n0(gen.riesgo_asis - gen.riesgo_tobe)}",
        f"{(gen.riesgo_asis - gen.riesgo_tobe) / gen.riesgo_asis:.0%} menos inventario en riesgo")

    izq, der = st.columns([1.15, 1])
    with izq:
        comp = gen.componentes
        fig = go.Figure()
        colores = {"Vencido": "#B23B3B", "Dañado": AMBAR, "Sin rotación": "#6C7A89"}
        for c in ["Vencido", "Dañado", "Sin rotación"]:
            x = comp[comp["componente"] == c]
            fig.add_bar(name=c, x=x["escenario"].map({"As-Is": "As-Is (actual)", "To-Be": "To-Be (propuesta)"}),
                        y=x["pct"], marker_color=colores[c], text=[pc(v) if v >= 0.015 else "" for v in x["pct"]],
                        hovertemplate=c + ": %{y:.2%}<extra></extra>",
                        textposition="inside", insidetextanchor="middle", textfont=dict(color="white", size=13))
        tot = comp.groupby("escenario")["pct"].sum()
        fig.add_scatter(x=["As-Is (actual)", "To-Be (propuesta)"], y=tot.values, mode="text",
                        text=[f"<b>{pc(v)}</b>" for v in tot.values], textposition="top center",
                        textfont=dict(size=15), showlegend=False, hoverinfo="skip")
        fig.add_hline(y=gen.meta_vejez, line_dash="dash", line_color=ROJO, line_width=2,
                      annotation_text=f"Meta {pc(gen.meta_vejez)}", annotation_font_color=ROJO,
                      annotation_position="top right")
        fig.update_layout(barmode="stack", bargap=0.45)
        estilo(fig, "Índice de vejez: de qué está compuesto", 420)
        fig.update_yaxes(tickformat=".0%", title="% del inventario total", range=[0, max(tot.max() * 1.18, 0.08)])
        grafico(fig)
        leer("Cada barra es el índice de vejez completo, y sus partes muestran cuánto aporta el inventario "
             "<b>vencido</b>, el <b>dañado</b> y el que está <b>sin rotación</b>. La barra de la izquierda es "
             f"hoy ({pc(gen.vejez_asis)}); la de la derecha es con las mejoras ({pc(gen.vejez_tobe)}). "
             "Mientras más baja la barra, mejor. La línea roja es la meta.")
    with der:
        fig = go.Figure()
        y = [f"OE{o['n']} · {kpis.OBJETIVOS[o['n']]['corto']}" for o in OBJ]
        fig.add_bar(y=y, x=[o["mejora"] for o in OBJ], orientation="h",
                    marker_color=[SEM[o["estado"]] for o in OBJ],
                    text=[f"{o['mejora']:.0%}" for o in OBJ], textposition="outside", cliponaxis=False)
        estilo(fig, "Cuánto mejora cada objetivo", 420, leyenda=False, margen_izq=250)
        fig.update_xaxes(tickformat=".0%", range=[0, 1.12], title="Mejora frente a hoy")
        fig.update_yaxes(autorange="reversed")
        grafico(fig)
        leer("Cada barra es un objetivo. Su largo dice <b>cuánto mejora su indicador</b> respecto a hoy: "
             "80 % significa que el problema se reduce en 8 de cada 10 partes. El color indica si el valor To-Be "
             "<b>cumple su meta</b> (verde), queda <b>en alerta</b> (ámbar) o <b>no la cumple</b> (rojo).")

    seccion("Los 5 objetivos de un vistazo")
    for fila in (OBJ[:3], OBJ[3:]):
        cols = st.columns(3)
        for col, o in zip(cols, fila):
            ob = kpis.OBJETIVOS[o["n"]]
            col.markdown(
                f'<div class="card"><div class="oe">{ICON[o["n"]]}<div><div class="t4">OE{o["n"]} · {ob["nombre"]}</div>'
                f'<div class="sub">{o["ind"]}</div></div></div>'
                f'<div style="display:flex;gap:18px;margin-top:10px;align-items:flex-end">'
                f'<div><div class="et">As-Is</div><div class="va" style="color:{GR}">{o["fmt"](o["asis"])}</div></div>'
                f'<div style="font-size:1.4rem;color:{GR};padding-bottom:4px">→</div>'
                f'<div><div class="et">To-Be</div><div class="va" style="color:{AZUL}">{o["fmt"](o["tobe"])}</div></div>'
                f'</div>{pill(o["estado"])}</div>', unsafe_allow_html=True)
        if len(fila) == 2:
            v = fc_gen
            cols[2].markdown(
                f'<div class="card"><div class="oe">{ICON["caja"]}<div><div class="t4">Evaluación económica</div>'
                f'<div class="sub">Flujo de caja a 5 años (detalle en la pestaña Flujo de caja)</div></div></div>'
                f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px 14px;margin-top:10px">'
                f'<div><div class="et">VAN</div><div class="va" style="font-size:1.3rem">USD {n0(fc.van)}</div></div>'
                f'<div><div class="et">TIR vs COK</div><div class="va" style="font-size:1.3rem">{pc(fc.tir)} vs {pc(fc.cok)}</div></div>'
                f'<div><div class="et">B/C</div><div class="va" style="font-size:1.3rem">{fbc(fc.bc)}</div></div>'
                f'<div><div class="et">Recuperación</div><div class="va" style="font-size:1.3rem">'
                f'{f"{fc.prc:.1f} años" if fc.prc else "No se recupera"}</div></div></div>'
                f'{pill(v, ("Viable · " + SEM_TXT[v].lower()) if fc.van > 0 else "No viable")}</div>', unsafe_allow_html=True)
        st.write("")

    seccion("Cuadro comparativo de indicadores")
    st.dataframe(pd.DataFrame({
        "Objetivo": [f"OE{o['n']}" for o in OBJ],
        "Herramienta": [kpis.OBJETIVOS[o["n"]]["corto"] for o in OBJ],
        "Indicador": [o["ind"] for o in OBJ],
        "As-Is": [o["fmt"](o["asis"]) for o in OBJ],
        "To-Be": [o["fmt"](o["tobe"]) for o in OBJ],
        "Mejora": [f"{o['mejora']:.0%}" for o in OBJ],
        "Estado To-Be": [SEM_TXT[o["estado"]] for o in OBJ],
    }), hide_index=True, width="stretch")

    brecha = gen.vejez_tobe - gen.meta_vejez
    rec = []
    if brecha > 0:
        mayor = gen.componentes[gen.componentes["escenario"] == "To-Be"].sort_values("soles").iloc[-1]
        rec.append(f"El índice de vejez baja de {pc(gen.vejez_asis)} a {pc(gen.vejez_tobe)}, pero todavía está "
                   f"<b>{brecha * 100:.1f} puntos sobre la meta</b> de {pc(gen.meta_vejez)}. Lo que más pesa en el To-Be "
                   f"es el inventario <b>{mayor['componente'].lower()}</b> (S/ {n0(mayor['soles'])}); ahí conviene "
                   "reforzar la siguiente etapa.")
    else:
        rec.append(f"Con las cinco herramientas, el índice de vejez llega a {pc(gen.vejez_tobe)} y <b>cumple la meta</b> "
                   f"de {pc(gen.meta_vejez)}.")
    no_cumplen = [f"OE{o['n']}" for o in OBJ if o["estado"] != "verde"]
    if no_cumplen:
        rec.append(f"Prestar atención a {', '.join(no_cumplen)}: su valor To-Be no llega al verde del semáforo.")
    rec.append("Implementar en este orden: primero OE5 (ubicaciones codificadas y registros confiables) y OE4 "
               "(layout), porque las demás herramientas necesitan saber dónde está cada producto; luego OE1, OE2 y OE3.")
    rec.append("Medir los indicadores cada mes con las mismas fórmulas del tablero, para comprobar que la mejora "
               "se sostiene en el tiempo.")
    recomendaciones(rec)

# ============================================================================
# 1. OE1 · KANBAN
# ============================================================================
with TABS[1]:
    encabezado_oe(1)
    o = OBJ[0]
    with panel(1, "Valores iniciales = Excel"):
        a, b = st.columns([3, 1])
        a.slider("Nivel de servicio (%)", 80.0, 99.9, step=0.5, format="%.1f %%", key="o1_ns",
                 help="Probabilidad de no quedarse sin stock durante el tiempo de entrega")
        b.write(""); b.write("")
        b.button("Restaurar OE1", key="rstp_o1", on_click=restaurar, args=("o1_",), width="stretch")
    fila_kpis(o, "30 días", "Verde del semáforo (≤ 30 días)")
    st.write("")
    cols = st.columns(4)
    kpi(cols[0], "Rotación del inventario", f"{o1['rot_asis']:.1f} → {o1['rot_tobe']:.1f}", "veces al año")
    kpi(cols[1], "Capital de trabajo liberado", f"S/ {n0(o1['capital_liberado'])}", "dinero que deja de estar parado")
    kpi(cols[2], "Ahorro anual en costo de mantener", f"S/ {n0(o1['ahorro_mantener'])}",
        f"con una tasa de mantener de {ss['o1_h']:.0f} %")
    kpi(cols[3], "Nivel de servicio", f"{ss['o1_ns']:.1f} %", f"Z = {o1['z']:.3f}")
    st.write("")

    with st.expander("Ajustar supuestos del Kanban (los valores iniciales son los del Excel)"):
        b, c = st.columns(2)
        b.number_input("Costo de hacer un pedido (S/)", 1.0, 5000.0, step=10.0, key="o1_s")
        c.number_input("Tasa anual de costo de mantener (%)", 1.0, 100.0, step=1.0, key="o1_h")
        cols = st.columns(len(KANBAN_SKUS))
        for col, sku in zip(cols, KANBAN_SKUS):
            nombre = O1.set_index("sku").loc[sku, "producto"]
            col.markdown(f"**{nombre}**")
            col.number_input(CAMPOS_SKU["lead_time_dias"], 0.0, 365.0, step=1.0, key=f"o1_{sku}_lead_time_dias")
            col.number_input(CAMPOS_SKU["demanda_diaria"], 0.001, 1e6, step=0.1, format="%.3f",
                             key=f"o1_{sku}_demanda_diaria")
            col.number_input(CAMPOS_SKU["sigma_diaria"], 0.0, 1e6, step=0.1, format="%.3f",
                             key=f"o1_{sku}_sigma_diaria")
            col.number_input(CAMPOS_SKU["und_contenedor"], 1.0, 10000.0, step=1.0, format="%.0f",
                             key=f"o1_{sku}_und_contenedor")
            col.number_input(CAMPOS_SKU["costo_unitario"], 0.01, 1e6, step=1.0, format="%.2f",
                             key=f"o1_{sku}_costo_unitario")
        boton_restaurar("o1_", "o1")

    k = o1_tab[o1_tab["politica"] == "Kanban"].copy()
    corto = {"CEM-425": "Cemento Andino", "LLV-2CIM": 'Llave esférica 2"', "COR-NMT": "Cordón vulcanizado",
             "TAN-25K": "Tanque 25,000 L"}
    izq, der = st.columns(2)
    with izq:
        t = o1_tab.copy()
        fig = barras_asis_tobe([corto.get(s, s) for s in t["sku"]], t["dias_asis"], t["dias_tobe"],
                               lambda v: f"{v:.1f}", "Días de inventario por producto", "días", meta=30,
                               meta_txt="Meta", alto=400)
        grafico(fig)
        leer("Cada par de barras es un producto estrella. La barra gris son los <b>días que hoy pasa el producto "
             "en el almacén</b> antes de venderse; la azul, los días con el Kanban. Mientras más corta la barra azul, "
             "menos dinero inmovilizado. El tanque baja a 0 porque se compra solo contra pedido.")
    with der:
        fig = go.Figure()
        y = [corto[s] for s in k["sku"]]
        for col_, nombre, color in [("t_verde", "Verdes: lote Q", VERDE), ("t_amarilla", "Amarillas: reorden", AMBAR),
                                    ("t_roja", "Rojas: stock de seguridad", ROJO)]:
            fig.add_bar(y=y, x=k[col_], name=nombre, orientation="h", marker_color=color,
                        text=k[col_].astype(int), textposition="inside", insidetextanchor="middle",
                        textfont=dict(color="white", size=14))
        fig.update_layout(barmode="stack", bargap=0.35)
        estilo(fig, "Tarjetas Kanban por producto", 400, margen_izq=150)
        leyenda_html(fig, [(VERDE, "Verdes: lote Q"), (AMBAR, "Amarillas: reorden"), (ROJO, "Rojas: stock de seguridad")])
        fig.update_xaxes(title="Número de tarjetas (1 tarjeta = 1 contenedor)")
        fig.update_yaxes(autorange="reversed")
        grafico(fig)
        leer("Cada barra es el tablero Kanban de un producto, y cada número es una cantidad de <b>tarjetas</b> "
             "(una por contenedor). Al vaciar un contenedor, su tarjeta se cuelga en el tablero de izquierda a derecha: "
             "cuando las tarjetas llegan a la parte <b>amarilla</b> se pide el lote; si llegan a la <b>roja</b>, "
             "se está usando el stock de seguridad.")

    seccion("Parámetros de reposición To-Be (se recalculan con los supuestos)")
    st.dataframe(pd.DataFrame({
        "Producto": k["producto"], "Tiempo de entrega (días)": k["lead_time"].map("{:.0f}".format),
        "Stock de seguridad": [f"{v:,.0f} {PLURAL.get(u, u)}" for v, u in zip(k["ss"].map(math.ceil), k["unidad"])],
        "Punto de reorden": [f"{math.ceil(v):,.0f}" for v in k["rop"]],
        "EOQ": [f"{v:,.1f}" for v in k["eoq"]],
        "Lote Q (contenedores completos)": [f"{q:,.0f} ({q / c:.0f} cont.)" for q, c in zip(k["q"], k["cont"])],
        "Tarjetas (verde / amarilla / roja)": [f"{int(a)} / {int(b)} / {int(c)} = {int(t)}" for a, b, c, t in
                                              zip(k["t_verde"], k["t_amarilla"], k["t_roja"], k["t_total"])],
        "Días To-Be": k["dias_tobe"].map("{:.1f}".format),
    }), hide_index=True, width="stretch")
    st.markdown('<div class="nota">SS = Z × σ × √(tiempo de entrega) · ROP = demanda diaria × tiempo de entrega + SS · '
                'EOQ = √(2 × demanda anual × costo de pedir / costo de mantener por unidad) · '
                'Inventario To-Be = SS + Q/2 · Año de 360 días.</div>', unsafe_allow_html=True)

    with st.expander("Cambios en el proceso (As-Is vs To-Be)"):
        p = d["o1_proc"].rename(columns={"etapa": "Etapa", "as_is": "As-Is", "to_be": "To-Be",
                                         "herramienta": "Herramienta", "responsable": "Responsable"})
        st.dataframe(p, hide_index=True, width="stretch")

    peor = k.sort_values("dias_tobe").iloc[-1]
    rec = [f"Implementar el tablero Kanban en los 3 productos con política Kanban: los días de inventario bajan de "
           f"<b>{o1['dias_asis']:.1f} a {o1['dias_tobe']:.1f}</b> y se liberan <b>S/ {n0(o1['capital_liberado'])}</b> "
           "de capital de trabajo."]
    if peor["lead_time"] >= 20:
        rec.append(f"El producto con más días To-Be es <b>{peor['producto']}</b> ({peor['dias_tobe']:.1f} días), por su "
                   f"tiempo de entrega de {peor['lead_time']:.0f} días. Negociar con el proveedor un plazo menor o "
                   "buscar un proveedor local bajaría su stock de seguridad y su punto de reorden.")
    if o1["dias_tobe"] > UMBRAL[1][0]:
        rec.append(f"Con estos supuestos los días To-Be ({o1['dias_tobe']:.1f}) superan la meta de 30 días: revisar el "
                   "nivel de servicio o el tamaño de los contenedores.")
    if ss["o1_ns"] >= 99:
        rec.append("Un nivel de servicio de 99 % o más casi duplica el stock de seguridad frente a 95 %: usarlo solo "
                   "para productos críticos.")
    rec.append("Pedir siempre el lote Q en contenedores completos y no aceptar excedentes en la recepción; "
               "cualquier compra fuera del tablero vuelve a generar sobrestock.")
    rec.append("Recalcular cada mes el stock de seguridad, el punto de reorden y el lote con el consumo real, y "
               "reimprimir las tarjetas si cambian.")
    recomendaciones(rec)

# ============================================================================
# 2. OE2 · FEFO
# ============================================================================
with TABS[2]:
    encabezado_oe(2)
    o = OBJ[1]
    meta2 = ss["o2_meta"] / 100
    with panel(2, "Valores iniciales = Excel"):
        a, b, c = st.columns([2, 2, 1])
        a.slider("Despachos que cumplen FEFO (%)", FEFO_INI, FEFO_FIN, step=1.0, format="%.0f %%", key="o2_fefo",
                 help=f"{FEFO_INI:.0f} % es la situación actual y {FEFO_FIN:.0f} % lo que logra el sistema según el Excel")
        b.selectbox("Periodo a comparar", list(O2_PERIODOS), key="o2_periodo")
        c.write(""); c.write("")
        c.button("Restaurar OE2", key="rstp_o2", on_click=restaurar, args=("o2_",), width="stretch")
    fila_kpis(o, pc(meta2, 2), f"Estándar del sector: {pc(r2['estandar'], 2)}")
    st.write("")
    ben2 = ss["o2_ben"] * f2
    bc2 = ben2 / ss["o2_inv"] if ss["o2_inv"] else float("nan")
    cols = st.columns(4)
    m = d["mensual"]
    kpi(cols[0], "Valor vencido a diciembre", f"S/ {n0(m['vencido'].iloc[-1])} → S/ {n0(venc_dic26)}",
        "2025 vs proyección 2026")
    kpi(cols[1], "Despachos conformes a FEFO", f"{FEFO_INI:.0f} % → {ss['o2_fefo']:.0f} %",
        "se despacha primero lo que vence primero")
    kpi(cols[2], "Inversión / pérdida evitada al año", f"S/ {n0(ss['o2_inv'])} / S/ {n0(ben2)}",
        "la pérdida evitada crece con el cumplimiento FEFO")
    kpi(cols[3], "Beneficio / costo", fbc(bc2), "por cada sol invertido",
        "verde" if bc2 >= 1.5 else "amarillo" if bc2 >= 1 else "rojo")
    st.write("")
    with st.expander("Ajustar supuestos del FEFO"):
        a, b, c = st.columns(3)
        a.number_input("Meta del índice de vencido (%)", 0.01, 10.0, step=0.05, format="%.2f", key="o2_meta")
        b.number_input("Inversión (S/)", 1.0, 1e7, step=500.0, key="o2_inv")
        c.number_input("Pérdida por vencimiento evitada al año (S/)", 0.0, 1e7, step=500.0, key="o2_ben")
        boton_restaurar("o2_", "o2")

    izq, der = st.columns([1.3, 1])
    with izq:
        mes = MESES
        asis = idx25.tolist()
        fig = go.Figure()
        if len(o2_meses_tobe) < 12:
            fig.add_vrect(x0=o2_meses_tobe[0] - 0.5, x1=o2_meses_tobe[-1] + 0.5, fillcolor="rgba(254,200,0,.15)",
                          line_width=0, annotation_text="Periodo To-Be evaluado", annotation_position="top left",
                          annotation_font_color=GR)
        fig.add_scatter(x=mes, y=asis, name="As-Is 2025 (actual)", mode="lines+markers", line=dict(color=ASIS, width=3))
        fig.add_scatter(x=mes, y=idx26, name="To-Be 2026 (con FEFO)", mode="lines+markers",
                        line=dict(color=TOBE, width=3))
        fig.add_hline(y=meta2, line_dash="dash", line_color=ROJO, line_width=2,
                      annotation_text=f"Meta {pc(meta2, 2)}", annotation_font_color=ROJO)
        for x_, y_, c_ in [(mes[-1], asis[-1], ASIS), (mes[-1], idx26[-1], TOBE)]:
            fig.add_annotation(x=x_, y=y_, text=f"<b>{pc(y_, 2)}</b>", showarrow=False, xanchor="left", xshift=8,
                               font=dict(color=c_, size=13))
        estilo(fig, "Índice de inventario vencido, mes a mes", 400)
        fig.update_yaxes(tickformat=".1%", title="% del inventario vencido", rangemode="tozero")
        grafico(fig)
        leer("La línea gris es el <b>porcentaje del inventario que estaba vencido</b> cada mes de 2025; la azul es la "
             "proyección de 2026 con FEFO. Mientras más baja la línea, menos mercadería se pierde por vencimiento. "
             "La línea roja es la meta. La franja amarilla marca los meses que se usan para el To-Be del periodo "
             "elegido; si bajas el cumplimiento FEFO, la línea azul se acerca a la gris.")
    with der:
        cv = d["o2_curva"]
        fig = go.Figure()
        fig.add_scatter(x=cv["semana"], y=cv["Promedio semanal"], mode="lines+markers", name="Cumplimiento FEFO",
                        line=dict(color=TOBE, width=3), fill="tozeroy", fillcolor="rgba(12,102,177,.10)")
        fig.add_hline(y=0.95, line_dash="dash", line_color=ROJO, line_width=2, annotation_text="Meta 95 %",
                      annotation_font_color=ROJO, annotation_position="bottom right")
        estilo(fig, "Adopción del FEFO por semana", 400, leyenda=False)
        fig.update_yaxes(tickformat=".0%", range=[0, 1.05], title="% de cumplimiento")
        fig.update_xaxes(title="Semana desde el inicio")
        grafico(fig)
        leer("Muestra qué tan bien se aplica el procedimiento FEFO cada semana (etiquetas QR, ubicación, escaneo y "
             "despacho). Empieza en 42 % y en unas 5 semanas pasa la meta de 95 %: es la <b>curva de aprendizaje</b> "
             "del personal.")

    rec = [f"Etiquetar con QR cada lote al ingresar y ubicar adelante lo que vence primero: el índice de vencido baja "
           f"de <b>{pc(o['asis'], 2)} a {pc(o['tobe'], 2)}</b> en promedio ({ss['o2_periodo'].lower()})."]
    if ss["o2_fefo"] < FEFO_FIN:
        rec.append(f"Con {ss['o2_fefo']:.0f} % de despachos conformes la mejora es parcial: cada punto de cumplimiento "
                   "que falta deja mercadería vencida en el almacén. Reforzar el escaneo antes de cargar.")
    if o["tobe"] > meta2:
        rec.append(f"El promedio To-Be ({pc(o['tobe'], 2)}) aún no llega a la meta de {pc(meta2, 2)}: los primeros meses "
                   "arrastran lotes antiguos. Liquidar o devolver al proveedor esos lotes en enero y febrero.")
    rec.append(f"El estándar del sector es {pc(r2['estandar'], 2)}: después de estabilizar el FEFO, fijar una meta más "
               "exigente para el segundo año.")
    rec.append("Revisar cada semana el reporte de lotes por vencer (pestaña Indicadores operativos) y mover a "
               "cuarentena los lotes con menos de 30 días.")
    rec.append("Capacitar en las primeras 4 semanas, que es cuando la adopción todavía está por debajo del 90 %.")
    recomendaciones(rec)

# ============================================================================
# 3. OE3 · ABC + ANTIGÜEDAD
# ============================================================================
with TABS[3]:
    encabezado_oe(3)
    o = OBJ[2]
    with panel(3, "Valores iniciales = Excel"):
        a, b, c, e = st.columns([1.3, 1.6, 1.8, 1])
        a.multiselect("Clase ABC", ["A", "B", "C"], key="o3_clases")
        b.select_slider("Días sin movimiento para considerar 'sin rotación'", [30, 60, 90, 120, 180], key="o3_umbral")
        c.slider("Stock sin rotación que se logra vender o liquidar (%)", 0.0, 100.0, step=0.5, format="%.1f %%", key="o3_recup",
                 help=f"Con {O3_RECUP0:.1f} % se llega al 5 % del Excel")
        e.write(""); e.write("")
        e.button("Restaurar OE3", key="rstp_o3", on_click=restaurar, args=("o3_",), width="stretch")
        if not ss["o3_clases"]:
            st.caption("No elegiste ninguna clase: se muestran las tres.")
    fila_kpis(o, pc(ss["o3_meta"] / 100, 1), f"Umbral de antigüedad: {ss['o3_umbral']} días")
    st.write("")
    with st.expander("Ajustar la meta de inventario sin rotación"):
        st.number_input("Meta de inventario sin rotación (%)", 0.5, 50.0, step=0.5, key="o3_meta")
        boton_restaurar("o3_", "o3")
    izq, der = st.columns([1.3, 1])
    with izq:
        t = o3_df.sort_values("dias_sin_mov", ascending=True)
        colores = [ROJO if v > ss["o3_umbral"] else VERDE for v in t["dias_sin_mov"]]
        fig = go.Figure()
        fig.add_bar(y=t["producto"], x=t["dias_sin_mov"], orientation="h", marker_color=colores,
                    text=[f"{dd} días · S/ {n0(v)} · clase {c}" for dd, v, c in zip(t["dias_sin_mov"], t["valor"], t["clase_abc"])],
                    textposition="outside", cliponaxis=False)
        fig.add_vline(x=ss["o3_umbral"], line_dash="dash", line_color=ROJO, line_width=2)
        fig.add_annotation(x=ss["o3_umbral"], y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                           text=f"<b>Límite: {ss['o3_umbral']} días</b>", font=dict(color=ROJO, size=13))
        estilo(fig, "Días sin movimiento por producto", 420, leyenda=False, margen_izq=230)
        fig.update_layout(margin=dict(t=80))
        fig.update_xaxes(title="Días desde la última salida", range=[0, max(t["dias_sin_mov"].max(), ss["o3_umbral"]) * 2.1])
        grafico(fig)
        leer("Cada barra es un producto de la muestra y su largo son los <b>días que lleva sin salir del almacén</b>. "
             "Las barras <b>rojas</b> pasan el límite y cuentan como inventario sin rotación; las verdes todavía rotan. "
             "Al lado se ve su valor y su clase ABC (A = los de más valor).")
    with der:
        fig = barras_asis_tobe(["% sin rotación"], [o3_asis], [o3_tobe], lambda v: pc(v), "Inventario sin rotación",
                               "% del valor de la muestra", meta=ss["o3_meta"] / 100, alto=400)
        fig.update_yaxes(tickformat=".0%", range=[0, max(o3_asis, o3_tobe, ss["o3_meta"] / 100, 0.01) * 1.25])
        grafico(fig)
        leer(f"La barra gris es el <b>porcentaje del valor que hoy está sin rotar</b> (S/ {n0(o3_sin)} de "
             f"S/ {n0(o3_total)}); la azul es lo que queda sin rotar si se vende o liquida el {ss['o3_recup']:.1f} % "
             "de ese stock con las estrategias. La línea roja es la meta.")
    seccion("Estrategia propuesta para cada producto sin rotación")
    t = o3_df[o3_df["dias_sin_mov"] > ss["o3_umbral"]].sort_values("valor", ascending=False)
    st.dataframe(pd.DataFrame({"Producto": t["producto"], "Clase ABC": t["clase_abc"],
                               "Días sin movimiento": t["dias_sin_mov"], "Valor (S/)": t["valor"].map(n0),
                               "Estrategia": t["estrategia"].fillna("Revisar con Comercial")}),
                 hide_index=True, width="stretch")
    rec = [f"Aplicar las estrategias de la tabla para recuperar unos <b>S/ {n0(o3_sin - o3_tobe * o3_total)}</b> "
           "de inventario detenido."]
    clase_a = t[t["clase_abc"] == "A"]
    if len(clase_a):
        rec.append(f"Atender primero los productos <b>clase A</b> sin rotación ({', '.join(clase_a['producto'])}): "
                   "son los de más valor y cada mes parados cuestan más.")
    rec.append("Revisar el reporte de antigüedad cada mes por tramos (0–30, 31–60, 61–90 y más de 90 días) y actuar "
               "cuando un producto pase los 60 días, antes de que llegue a 90.")
    rec.append("Coordinar con Compras para no volver a pedir productos que están en el tramo de más de 90 días.")
    recomendaciones(rec)

# ============================================================================
# 4. OE4 · SLP
# ============================================================================
with TABS[4]:
    encabezado_oe(4)
    o = OBJ[3]
    with panel(4, "Valores iniciales = Excel"):
        a, b, c, e = st.columns([1.8, 1.8, 1.3, 1])
        a.slider("SKU de riesgo alto reubicados según el SLP (%)", 0, 100, step=5, format="%d %%", key="o4_reub",
                 help="100 % = layout propuesto completo, como en el Excel")
        b.multiselect("Familia (gráfico P-Q)", FAMILIAS, key="o4_fam")
        c.multiselect("Riesgo de daño (gráfico P-Q)", RIESGOS, key="o4_riesgo")
        e.write(""); e.write("")
        e.button("Restaurar OE4", key="rstp_o4", on_click=restaurar, args=("o4_",), width="stretch")
    fila_kpis(o, "1.10 %", "Meta del objetivo")
    st.write("")
    cols = st.columns(3)
    kpi(cols[0], "Valor dañado al año", f"S/ {n0(d['base']['danado'])} → S/ {n0(o4_danado_tobe)}")
    kpi(cols[1], "Pérdida por daño evitada", f"S/ {n0(o4_perdida)}", "al año")
    kpi(cols[2], "SKU en ubicación de riesgo alto", f"{pc(lay.iloc[0, 0], 0)} → {pc(lay_riesgo_tobe, 0)}")
    st.write("")
    with st.expander("Ajustar los cortes del análisis P-Q"):
        a, b = st.columns(2)
        a.slider("Clase A hasta el % acumulado de consumo", 50, 90, key="o4_a")
        b.slider("Clase B hasta el % acumulado de consumo", 60, 99, key="o4_b")
        boton_restaurar("o4_", "o4")
    t = o4_df[o4_df["familia"].isin(ss["o4_fam"] or FAMILIAS) & o4_df["riesgo_dano"].isin(ss["o4_riesgo"] or RIESGOS)].copy()
    if len(t) < len(o4_df):
        st.caption(f"Gráfico filtrado: {len(t)} de {len(o4_df)} productos. Las clases A, B y C se calculan con los 30.")
    t["corto"] = [p if len(p) <= 22 else p[:21].rstrip() + "…" for p in t["producto"]]
    fig = go.Figure()
    col_cl = {"A": AZUL, "B": "#7FB2DD", "C": "#C9D3DC"}
    for cl in ["A", "B", "C"]:
        x = t[t["clase"] == cl]
        fig.add_bar(x=x["corto"], y=x["consumo_anual"], name=f"Clase {cl}", marker_color=col_cl[cl],
                    customdata=x["producto"], hovertemplate="%{customdata}<br>%{y:,.0f} unidades al año<extra></extra>")
    fig.add_scatter(x=t["corto"], y=t["pct_acum"], name="% acumulado", yaxis="y2", mode="lines+markers",
                    line=dict(color=OSCURO, width=2.5))
    for v, txt in [(a_corte, "A"), (b_corte, "B")]:
        fig.add_hline(y=v, yref="y2", line_dash="dash", line_color=ROJO, line_width=1.5,
                      annotation_text=f"Corte {txt}: {v:.0%}", annotation_font_color=ROJO,
                      annotation_position="top right")
    estilo(fig, "Análisis P-Q: qué productos se mueven más", 560)
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", tickformat=".0%", range=[0, 1.05], showgrid=False,
                                  dtick=0.2, tickfont=dict(size=13), title="% acumulado del consumo"),
                      barmode="overlay", margin=dict(r=80, b=170))
    fig.update_layout(yaxis_title="Consumo anual (unidades)")
    fig.update_xaxes(tickangle=-45, tickfont=dict(size=11))
    grafico(fig)
    leer("Las barras son los productos ordenados de <b>mayor a menor consumo</b>; la línea oscura suma el consumo "
         "acumulado. Los de <b>clase A</b> (azul fuerte) son pocos productos que concentran la mayor parte del movimiento: "
         "por eso se ubican más cerca del despacho. Los cortes se pueden mover en Ajustar.")
    izq, der = st.columns(2)
    with izq:
        fig = barras_asis_tobe(["Índice de dañado"], [o4_asis], [o4_tobe], lambda v: pc(v, 2),
                               "Índice de mercadería dañada", "% del inventario", meta=0.011, meta_txt="Meta", alto=380)
        fig.update_yaxes(tickformat=".1%", range=[0, r4["indice_asis"] * 1.3])
        grafico(fig)
        leer("La barra gris es el <b>porcentaje del inventario que hoy se daña</b>; la azul, con el nuevo layout. "
             "Al quitar productos del piso y los pasillos, se daña menos de la mitad.")
    with der:
        nombres = ["SKU en ubicación de riesgo alto (mejor si baja)", "Relaciones A y E cumplidas (mejor si sube)",
                   "Relaciones X separadas (mejor si sube)"]
        fig = barras_asis_tobe(nombres, lay["as_is"].tolist(), [lay_riesgo_tobe] + lay["to_be"].tolist()[1:], lambda v: pc(v, 0),
                               "Indicadores del layout", "%", alto=380, horizontal=True)
        fig.update_xaxes(tickformat=".0%", range=[0, 1.2])
        fig.update_layout(margin=dict(l=300))
        grafico(fig)
        leer("Compara el layout actual (gris) con el propuesto (azul). Las relaciones <b>A y E</b> son áreas que deben "
             "estar juntas y las <b>X</b> son áreas que deben estar separadas, según el método SLP.")
    with st.expander("Cambios en el proceso de recepción y ubicación"):
        st.dataframe(d["o4_proc"].rename(columns={"n": "N.°", "as_is": "As-Is", "to_be": "To-Be",
                                                  "responsable": "Responsable", "cambio": "Cambio"}),
                     hide_index=True, width="stretch")
    altos = o4_df[o4_df["riesgo_dano"] == "Alto"]
    t = o4_df
    rec = [f"Redistribuir el almacén según el SLP: el índice de dañado baja de <b>{pc(o4_asis, 2)} a "
           f"{pc(o4_tobe, 2)}</b> y se evitan <b>S/ {n0(o4_perdida)}</b> de pérdida al año.",
           f"Hay <b>{len(altos)} productos con riesgo de daño alto</b> (pesados, líquidos o voluminosos). Asignarles "
           "posiciones bajas del rack o zona de piso demarcada, nunca pasillos.",
           f"Ubicar los {int((t['clase'] == 'A').sum())} productos clase A cerca del área de despacho para reducir "
           "recorridos y manipulación.",
           "Demarcar pasillos y zonas con pintura y señalización, y revisar cada mes que no haya mercadería en el piso."]
    if ss["o4_reub"] < 100:
        rec.insert(1, f"Solo se reubica el {ss['o4_reub']} % de los SKU de riesgo alto: con el resto todavía en piso o "
                      "pasillo, el índice de dañado no llega a la meta. Priorizar los más pesados y voluminosos.")
    recomendaciones(rec)

# ============================================================================
# 5. OE5 · ERI
# ============================================================================
with TABS[5]:
    encabezado_oe(5)
    o = OBJ[4]
    meta5 = ss["o5_meta"] / 100
    with panel(5, "Valores iniciales = Excel"):
        a, b, c = st.columns([2, 1.6, 1])
        a.slider("Semana del programa de conteos", 19, 26, key="o5_semana",
                 help="El To-Be es el ERI de las 4 semanas que terminan en la semana elegida (26 = semanas 23 a 26, "
                      "como el Excel)")
        b.multiselect("Clase ABC", ["A", "B", "C"], key="o5_clases")
        c.write(""); c.write("")
        c.button("Restaurar OE5", key="rstp_o5", on_click=restaurar, args=("o5_",), width="stretch")
        if not ss["o5_clases"]:
            st.caption("No elegiste ninguna clase: se muestran las tres.")
    fila_kpis(o, pc(meta5, 1), "Meta del objetivo")
    st.write("")
    cols = st.columns(3)
    kpi(cols[0], "Faltantes valorizados (As-Is)", f"S/ {n0(abs(r5['faltantes_soles']))}", "conteo base de 350 ítems")
    kpi(cols[1], "Sobrantes valorizados (As-Is)", f"S/ {n0(r5['sobrantes_soles'])}")
    kpi(cols[2], "Programa de conteos", "A mensual · B trimestral · C semestral")
    st.write("")
    with st.expander("Ajustar la meta del ERI"):
        st.number_input("Meta de exactitud del registro (%)", 80.0, 100.0, step=0.5, key="o5_meta")
        boton_restaurar("o5_", "o5")
    izq, der = st.columns([1.3, 1])
    with izq:
        e = kpis.eri_semanal(o5_clases)
        fig = go.Figure()
        fig.add_vrect(x0=o5_sem - 3.5, x1=o5_sem + 0.5, fillcolor="rgba(254,200,0,.18)", line_width=0,
                      annotation_text="Semanas del To-Be", annotation_position="top left", annotation_font_color=GR)
        fig.add_scatter(x=e["semana"], y=e["eri"], mode="lines+markers", name="ERI semanal",
                        line=dict(color=TOBE, width=3))
        fig.add_hline(y=meta5, line_dash="dash", line_color=ROJO, line_width=2, annotation_text=f"Meta {pc(meta5)}",
                      annotation_font_color=ROJO, annotation_position="bottom right")
        fig.add_hline(y=o5_asis, line_dash="dot", line_color=ASIS, line_width=2,
                      annotation_text=f"Antes: {pc(o5_asis)}", annotation_font_color=GR,
                      annotation_position="bottom left")
        estilo(fig, "Exactitud del registro, semana a semana", 400, leyenda=False)
        fig.update_yaxes(tickformat=".0%", range=[0.8, 1.0], title="% de ítems donde sistema = conteo")
        fig.update_xaxes(title="Semana del programa de conteos")
        grafico(fig)
        leer("Cada punto es una semana de conteos cíclicos y dice <b>en qué porcentaje de los productos contados el "
             "sistema coincidía con lo físico</b>. La línea gris punteada es cómo estaba antes; la roja, la meta. "
             "La línea sube a medida que se corrigen ubicaciones y registros. La franja amarilla son las 4 semanas "
             "que se promedian para el To-Be.")
    with der:
        ec = kpis.eri_por_clase(o5_sem)
        fig = barras_asis_tobe([f"Clase {c}" for c in ["A", "B", "C"]],
                               ec[ec["periodo"] == "As-Is"]["eri"].tolist(), ec[ec["periodo"] == "To-Be"]["eri"].tolist(),
                               lambda v: pc(v), "ERI por clase de producto", "ERI", meta=meta5, alto=400)
        fig.update_yaxes(tickformat=".0%", range=[0.7, 1.04])
        grafico(fig)
        leer("Compara la exactitud antes (gris) y después (azul) para cada clase ABC. La clase A se cuenta más seguido "
             "porque son los productos de mayor valor.")
    c = d["o5_causas"].sort_values("n")
    fig = go.Figure()
    fig.add_bar(y=c["causa"], x=c["n"], orientation="h", marker_color=[ROJO if i >= len(c) - 2 else "#9AA6B2" for i in range(len(c))],
                text=c["n"], textposition="outside", cliponaxis=False)
    estilo(fig, "Causas de las diferencias de inventario (conteo base)", 360, leyenda=False, margen_izq=220)
    fig.update_xaxes(title="Número de ítems con diferencia")
    grafico(fig)
    leer("Cada barra es una causa de que el sistema no coincida con lo físico. Las dos <b>rojas</b> son las más "
         "frecuentes: mala ubicación y error de recepción, que son justo las que atacan la codificación de ubicaciones "
         "y el nuevo proceso de recepción.")
    rec = [f"Codificar todas las ubicaciones con etiqueta y código de barras: el ERI sube de <b>{pc(o5_asis)} a "
           f"{pc(o5_tobe)}</b> (semanas {o5_sem - 3} a {o5_sem})."]
    if o["tobe"] < meta5:
        rec.append(f"El ERI final ({pc(o['tobe'])}) no llega a la meta de {pc(meta5)}: reforzar los conteos de la clase C, "
                   "que es la que menos mejora.")
    rec.append("La causa principal es la <b>mala ubicación</b>: exigir el escaneo de la ubicación en cada ingreso y "
               "cada despacho.")
    rec.append("Mantener el calendario de conteos (A mensual, B trimestral, C semestral) y analizar la causa de cada "
               "diferencia, no solo corregir la cantidad.")
    recomendaciones(rec)

# ============================================================================
# 6. FLUJO DE CAJA
# ============================================================================
with TABS[6]:
    titulo("caja", "Flujo de caja y evaluación económica del proyecto",
           "Flujo de caja económico a 5 años, en dólares, con los ahorros de las cinco herramientas.")
    cols = st.columns(4)
    kpi(cols[0], "VAN (valor actual neto)", f"USD {n0(fc.van)}", "ganancia hoy, después de recuperar la inversión",
        fc_est["VAN"], "Positivo" if fc.van > 0 else "Negativo")
    kpi(cols[1], "TIR vs COK", f"{pc(fc.tir)}", f"contra un COK de {pc(fc.cok, 2)}", fc_est["TIR"],
        ("TIR ≥ 2 × COK" if fc_est["TIR"] == "verde" else "TIR > COK" if fc_est["TIR"] == "amarillo" else "TIR < COK"))
    kpi(cols[2], "Beneficio / costo", fbc(fc.bc), "valor recuperado por cada dólar invertido", fc_est["B/C"])
    kpi(cols[3], "Periodo de recuperación", f"{fc.prc:.1f} años" if fc.prc else "Más de 5 años",
        f"se recupera durante el año {fc.prc_anio}" if fc.prc_anio else "no se recupera en el horizonte", fc_est["PRC"])
    st.write("")
    txt = {"verde": "El proyecto es viable y todos los indicadores están en verde.",
           "amarillo": "El proyecto es viable (VAN positivo y TIR mayor que el COK), pero algún indicador está en alerta.",
           "rojo": "Con estos supuestos el proyecto no es viable: algún indicador está en rojo."}[fc_gen]
    st.markdown(f'<div class="veredicto" style="background:{SEM[fc_gen]}"><b>Decisión: '
                f'{"VIABLE" if fc.van > 0 and fc.tir and fc.tir > fc.cok else "NO VIABLE"}.</b> {txt}</div>',
                unsafe_allow_html=True)
    st.write("")

    with st.expander("Ajustar supuestos del flujo de caja (los valores iniciales son los del Excel)"):
        seccion("Inversión inicial por objetivo (USD)")
        cols = st.columns(5)
        for i, col in enumerate(cols, start=1):
            col.number_input(f"OE{i}", 0.0, 1e7, step=50.0, key=f"fc_inv_oe{i}")
        a, b = st.columns(2)
        a.checkbox("Incluir contingencia", key="fc_contingencia")
        b.number_input("Contingencia (%)", 0.0, 50.0, step=1.0, key="fc_pct_contingencia")
        seccion("Ahorros")
        a, b, c = st.columns(3)
        a.checkbox("Tomar el ahorro Kanban de la pestaña OE1", key="fc_kanban_auto",
                   help="Si está marcado, el ahorro cambia cuando cambias los supuestos del Kanban")
        b.number_input("Ahorro Kanban manual (S/ al año)", 0.0, 1e8, step=1000.0, key="fc_kanban_manual",
                       disabled=ss["fc_kanban_auto"])
        c.number_input("Tipo de cambio (USD por S/ 1)", 0.05, 2.0, step=0.01, format="%.3f", key="fc_usd_por_sol")
        st.markdown("**% del ahorro Kanban que se logra cada año** (implementación gradual)")
        cols = st.columns(5)
        for i, col in enumerate(cols):
            col.number_input(f"Año {i + 1} (%)", 0.0, 100.0, step=5.0, key=f"fc_aprov_{i}")
        st.markdown("**Ahorros adicionales de FEFO, ABC, SLP y ERI (USD)**")
        cols = st.columns(5)
        for i, col in enumerate(cols):
            col.number_input(f"Año {i + 1}", 0.0, 1e7, step=100.0, key=f"fc_adic_{i}")
        seccion("Costos e impuestos")
        a, b, c = st.columns(3)
        a.number_input("Costos operativos anuales (USD)", 0.0, 1e7, step=100.0, key="fc_costo_op")
        b.number_input("Depreciación anual (USD)", 0.0, 1e7, step=100.0, key="fc_depreciacion")
        c.number_input("Impuesto a la renta (%)", 0.0, 60.0, step=0.5, key="fc_ir")
        seccion("Costo de oportunidad del capital (COK) con CAPM")
        cols = st.columns(4)
        cols[0].number_input("Tasa libre de riesgo Rf (%)", 0.0, 20.0, step=0.1, key="fc_rf")
        cols[1].number_input("Beta apalancada β", 0.0, 3.0, step=0.01, format="%.4f", key="fc_beta")
        cols[2].number_input("Prima de mercado Rm − Rf (%)", 0.0, 20.0, step=0.1, key="fc_prima")
        cols[3].number_input("Riesgo país (%)", 0.0, 10.0, step=0.01, key="fc_riesgo_pais")
        st.markdown(f"COK = Rf + β × (Rm − Rf) + riesgo país = **{pc(fc.cok, 2)}**")
        boton_restaurar("fc_", "fc")

    izq, der = st.columns([1.3, 1])
    with izq:
        anios = ["Año 0", "Año 1", "Año 2", "Año 3", "Año 4", "Año 5"]
        fig = go.Figure()
        fig.add_bar(x=anios[:1], y=fc.flujos[:1], name="Inversión (sale dinero)", marker_color=ROJO,
                    text=[n0(fc.flujos[0])], textposition="outside", cliponaxis=False)
        fig.add_bar(x=anios[1:], y=fc.flujos[1:], name="Flujo de caja del año",
                    marker_color=[ROJO if v < 0 else TOBE for v in fc.flujos[1:]],
                    text=[n0(v) for v in fc.flujos[1:]], textposition="outside", cliponaxis=False)
        fig.add_scatter(x=anios, y=fc.acumulado, name="Acumulado descontado (recuperación)", mode="lines+markers",
                        line=dict(color=AMARILLO, width=4), marker=dict(size=9, color=AMARILLO,
                                                                         line=dict(color=OSCURO, width=1.5)))
        fig.add_hline(y=0, line_color=TX, line_width=1.5)
        if fc.prc_anio:
            fig.add_annotation(x=anios[fc.prc_anio], y=fc.acumulado[fc.prc_anio], text="<b>Aquí se recupera<br>la inversión</b>",
                               showarrow=True, arrowhead=2, ax=-20, ay=80, font=dict(color=OSCURO, size=13),
                               bgcolor="white")
        estilo(fig, "Flujo de caja económico (USD)", 440, margen_izq=85)
        leyenda_html(fig, [(ROJO, "Inversión (sale dinero)"), (TOBE, "Flujo de caja del año"),
                           (AMARILLO, "Acumulado descontado: muestra cuándo se recupera")])
        fig.update_yaxes(title="Dólares (USD)", tickformat=",.0f")
        grafico(fig)
        leer("La barra <b>roja</b> es la inversión del año 0 (sale dinero). Las <b>azules</b> son lo que el proyecto "
             "deja cada año después de costos e impuestos. La línea <b>amarilla</b> va sumando esos flujos traídos a hoy: "
             "mientras está bajo cero, la inversión todavía no se recupera; cuando cruza el cero, ya se recuperó, y el "
             "valor final de la línea es el VAN.")
    with der:
        factores = list(range(50, 155, 5))
        vans = []
        for f_ in factores:
            vans.append(finanzas.calcular(sup, ahorro_k, f_ / 100).van)
        fig = go.Figure()
        fig.add_scatter(x=[f / 100 for f in factores], y=vans, mode="lines", line=dict(color=TOBE, width=3),
                        name="VAN")
        fig.add_hline(y=0, line_color=ROJO, line_dash="dash", annotation_text="VAN = 0 (punto de equilibrio)",
                      annotation_font_color=ROJO, annotation_position="bottom right")
        fig.add_vline(x=1, line_color=GR, line_dash="dot", annotation_text="Escenario base", annotation_font_color=GR)
        cruce = next((f for f, v in zip(factores, vans) if v >= 0), None)
        estilo(fig, "¿Y si el ahorro Kanban fuera menor?", 440, leyenda=False)
        fig.update_xaxes(tickformat=".0%", title="Ahorro Kanban logrado respecto al previsto")
        fig.update_yaxes(title="VAN (USD)", tickformat=",.0f")
        grafico(fig)
        leer("Es un <b>análisis de sensibilidad</b>: muestra qué pasa con el VAN si el ahorro del Kanban sale menor o "
             f"mayor que lo previsto. Mientras la línea esté sobre la raya roja, el proyecto sigue siendo rentable"
             f"{f'; eso pasa desde un {cruce} % del ahorro previsto' if cruce else ''}.")

    seccion("Detalle del flujo de caja (USD)")
    st.dataframe(fc.tabla.map(lambda v: "" if v is None or (isinstance(v, float) and math.isnan(v))
                              else f"{(0.0 if abs(v) < 0.005 else v):,.2f}"),
                 width="stretch", height=36 * (len(fc.tabla) + 1) + 4)
    with st.expander("Cómo se calcula cada indicador"):
        st.markdown(
            "- **VAN** = suma de los flujos de cada año divididos entre (1 + COK)<sup>año</sup>, menos la inversión. "
            "Si es positivo, el proyecto gana más de lo que exige el COK.\n"
            "- **TIR** = la tasa que hace VAN = 0. Se compara con el **COK**: si TIR > COK, conviene invertir.\n"
            "- **B/C** = valor presente de los flujos de los años 1 a 5 / inversión inicial.\n"
            "- **PRC** = tiempo en que el flujo acumulado descontado llega a cero.\n"
            "- **COK (CAPM)** = Rf + β × (Rm − Rf) + riesgo país.\n"
            "- Semáforo: VAN verde si es positivo; TIR verde si ≥ 2 × COK y ámbar si ≥ COK; B/C verde si ≥ 1.5 y "
            "ámbar si ≥ 1; PRC verde si ≤ 2.5 años y ámbar si ≤ 5 años.", unsafe_allow_html=True)
    rec = []
    if fc.van > 0:
        rec.append(f"Invertir: con USD {n0(fc.inversion)} el proyecto genera un VAN de <b>USD {n0(fc.van)}</b> y una "
                   f"TIR de <b>{pc(fc.tir)}</b>, mayor que el COK de {pc(fc.cok, 2)}.")
    else:
        rec.append(f"Con estos supuestos el VAN es negativo (USD {n0(fc.van)}): revisar las inversiones más altas o "
                   "subir el ahorro esperado antes de decidir.")
    if fc.prc and fc.prc > 2.5:
        rec.append(f"La inversión se recupera en {fc.prc:.1f} años porque el ahorro se cuenta de forma gradual (desde "
                   f"{ss['fc_aprov_0']:.0f} % el primer año). Acelerar la implementación del Kanban adelanta la recuperación.")
    inv = {f"OE{i}": ss[f"fc_inv_oe{i}"] for i in range(1, 6)}
    mayor = max(inv, key=inv.get)
    if sum(inv.values()) > 0:
        rec.append(f"La inversión más alta es la de <b>{mayor}</b> (USD {n0(inv[mayor])}, "
               f"{inv[mayor] / sum(inv.values()):.0%} del total): cotizar con más de un proveedor.")
    else:
        rec.append("La inversión total está en cero: ingresar los montos de cada objetivo para evaluar el proyecto.")
    if ss["fc_beta"] < 0.3:
        rec.append(f"La beta usada es {ss['fc_beta']:.4f}, muy por debajo de lo habitual (0.6 a 1.2). Si se usa una beta "
                   "más alta el COK sube; conviene justificar el valor o mostrar el resultado con ambos.")
    rec.append("Los ahorros de FEFO, ABC, SLP y ERI en el flujo son conservadores frente a las pérdidas evitadas de cada "
               "objetivo; si se valida un ahorro mayor, el VAN mejora.")
    recomendaciones(rec)

# ============================================================================
# 7. INDICADORES OPERATIVOS (SIMULADOS)
# ============================================================================
with TABS[7]:
    titulo("ope", "Indicadores operativos del día a día",
           "Seguimiento de la operación del centro de distribución. Datos simulados: la empresa aún no registra esta "
           "información a diario.")
    oee = kpis.oee_logistico(30)
    res = oee["resumen"]
    cols = st.columns(4)
    kpi(cols[0], "OEE logístico (30 días)", pc(res["oee"]), "Disponibilidad × Rendimiento × Calidad",
        "verde" if res["oee"] >= .85 else "amarillo" if res["oee"] >= .65 else "rojo")
    kpi(cols[1], "Disponibilidad", pc(res["disponibilidad"]), "horas productivas / disponibles")
    kpi(cols[2], "Rendimiento", pc(res["rendimiento"]), "líneas por hora / estándar")
    kpi(cols[3], "Calidad", pc(res["calidad"]), "líneas sin error / preparadas")
    st.write("")
    p = oee["diario"]
    fig = go.Figure()
    fig.add_scatter(x=p["fecha"], y=p["oee"], mode="lines+markers", name="OEE diario", line=dict(color=TOBE, width=3))
    fig.add_hline(y=0.85, line_dash="dash", line_color=VERDE, annotation_text="Clase mundial 85 %",
                  annotation_font_color=VERDE)
    estilo(fig, "OEE logístico de la cuadrilla de picking, día a día", 360, leyenda=False)
    fig.update_xaxes(tickformat="%d/%m", title="Fecha (día/mes)")
    fig.update_yaxes(tickformat=".0%", title="OEE")
    grafico(fig)
    leer("Cada punto es un día. El OEE resume en un solo número qué tan bien se usa el tiempo de la cuadrilla: "
         "<b>cuánto tiempo trabaja, a qué ritmo y con cuántos errores</b>. La línea verde es el nivel de clase mundial.")

    seccion("Semáforo de reposición Kanban (hoy)")
    sem = kpis.semaforo_kanban()
    st.dataframe(pd.DataFrame({
        "Producto": sem["producto"], "Stock": sem["stock_cierre"].map(n0), "Stock de seguridad": sem["ss"].map(lambda v: n0(math.ceil(v))),
        "Punto de reorden": sem["rop"].map(lambda v: n0(math.ceil(v))), "En tránsito": sem["en_transito"].map(n0),
        "Cobertura (días)": sem["cobertura_dias"].map("{:.0f}".format), "Estado": sem["estado"], "Acción": sem["accion"],
    }).style.map(lambda v: {"Verde": f"background-color:{VERDE};color:white", "Amarillo": f"background-color:{AMBAR};color:white",
                            "Rojo": f"background-color:{ROJO};color:white"}.get(v, ""), subset=["Estado"]),
        hide_index=True, width="stretch")
    sku = st.selectbox("Ver el stock de un producto", sem["sku"],
                       format_func=lambda s: sem.set_index("sku").loc[s, "producto"])
    s_ = d["sim_stock"][d["sim_stock"]["sku"] == sku]
    fig = go.Figure()
    fig.add_scatter(x=s_["fecha"], y=s_["stock_cierre"], name="Stock al cierre", mode="lines",
                    line=dict(color=TOBE, width=3), fill="tozeroy", fillcolor="rgba(12,102,177,.08)")
    fig.add_scatter(x=s_["fecha"], y=s_["rop"], name="Punto de reorden", mode="lines",
                    line=dict(color=AMBAR, width=2, dash="dash"))
    fig.add_scatter(x=s_["fecha"], y=s_["ss"], name="Stock de seguridad", mode="lines",
                    line=dict(color=ROJO, width=2, dash="dot"))
    estilo(fig, "Stock diario del producto seleccionado", 360)
    fig.update_xaxes(tickformat="%d/%m", title="Fecha (día/mes)")
    fig.update_yaxes(title="Unidades", rangemode="tozero")
    grafico(fig)
    leer("La línea azul es el stock de cada día. Cuando baja hasta la línea <b>ámbar</b> (punto de reorden) se emite el "
         "pedido, y cuando llega el lote el stock sube de golpe. Si la azul tocara la línea <b>roja</b>, se estaría "
         "usando el stock de seguridad.")

    seccion("Lotes por vencer")
    fam = st.selectbox("Familia", ["Todas"] + sorted(d["sim_lotes"]["familia"].unique()))
    lotes = kpis.lotes_fefo(fam)
    orden = ["Vencido", "Rojo", "Ámbar", "Verde"]
    conteo = lotes.groupby("estado")["valor_soles"].sum().reindex(orden).fillna(0)
    izq, der = st.columns([1, 1.4])
    with izq:
        fig = go.Figure()
        fig.add_bar(x=["Vencido", "Menos de 30 días", "31 a 90 días", "Más de 90 días"], y=conteo.values,
                    marker_color=["#5B1A1A", ROJO, AMBAR, VERDE], text=[f"S/ {n0(v)}" for v in conteo.values],
                    textposition="outside", cliponaxis=False)
        estilo(fig, "Valor de los lotes según días para vencer", 360, leyenda=False, margen_izq=95)
        fig.update_yaxes(title="Soles (S/)", tickformat=",.0f")
        grafico(fig)
        leer("Agrupa el valor de los lotes según cuánto les falta para vencer. Lo <b>rojo</b> hay que despacharlo "
             "primero; lo vencido va a cuarentena.")
    with der:
        urg = lotes[lotes["estado"].isin(["Vencido", "Rojo"])]
        st.markdown(f"**Lotes a despachar primero o pasar a cuarentena: {len(urg)}**")
        st.dataframe(pd.DataFrame({"Estado": urg["estado"].replace({"Rojo": "Menos de 30 días"}), "Lote": urg["lote"],
                                   "Producto": urg["producto"], "Ubicación": urg["ubicacion"],
                                   "Días para vencer": urg["dias_para_vencer"], "Valor (S/)": urg["valor_soles"].map(n0)}),
                     hide_index=True, width="stretch")

    recomendaciones([
        "Usar este panel en la reunión diaria de 10 minutos del almacén: OEE de ayer, productos en ámbar o rojo y "
        "lotes por vencer.",
        "Cuando la empresa registre estos datos en su sistema, reemplazar los datos simulados por los reales con el "
        "mismo formato de archivo.",
    ], "Cómo usar estos indicadores")

st.markdown('<div class="nota" style="margin-top:24px">Corporación La Sirena S.A.C. · CD Lurín · Proyecto final GEESOP '
            '2026-2 · Equipo 8. Cifras del Excel del proyecto; los indicadores operativos usan datos simulados.</div>',
            unsafe_allow_html=True)
