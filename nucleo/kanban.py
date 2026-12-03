"""
Modelo del Objetivo 1 (Kanban + ROP + EOQ), recalculable con supuestos editables.
Reproduce la hoja "Desarrollo Obj1": SS = Z·σ·√LT, ROP = d·LT + SS,
EOQ = √(2·D·S / H), lote Q en contenedores completos, inventario To-Be = SS + Q/2.
"""
import math
from statistics import NormalDist

import pandas as pd

DIAS_ANIO = 360
GLOBAL_BASE = dict(nivel_servicio=95.0, costo_pedido=120.0, tasa_mantener=26.0)


def z_de(nivel_pct: float) -> float:
    return NormalDist().inv_cdf(min(max(nivel_pct, 50.0), 99.9) / 100)


def calcular(skus: pd.DataFrame, nivel_servicio, costo_pedido, tasa_mantener):
    """
    skus: columnas sku, producto, unidad, und_contenedor, lead_time_dias, demanda_diaria,
          sigma_diaria, costo_unitario, politica, inv_prom_asis_soles.
    """
    z = z_de(nivel_servicio)
    h = tasa_mantener / 100
    filas = []
    for r in skus.itertuples(index=False):
        d = max(float(r.demanda_diaria), 1e-9)
        costo = float(r.costo_unitario)
        consumo_soles = d * DIAS_ANIO * costo
        dias_asis = r.inv_prom_asis_soles / consumo_soles * DIAS_ANIO
        if r.politica != "Kanban":
            filas.append(dict(sku=r.sku, producto=r.producto, unidad=r.unidad, politica=r.politica,
                              ss=None, rop=None, eoq=None, q=None, cont=r.und_contenedor,
                              t_verde=None, t_amarilla=None, t_roja=None, t_total=None,
                              inv_tobe_und=0.0, inv_asis_soles=r.inv_prom_asis_soles, inv_tobe_soles=0.0,
                              consumo_soles=consumo_soles, dias_asis=dias_asis, dias_tobe=0.0,
                              lead_time=r.lead_time_dias))
            continue
        cont = max(int(r.und_contenedor), 1)
        lt = max(float(r.lead_time_dias), 0.0)
        ss = z * float(r.sigma_diaria) * math.sqrt(lt)
        rop = d * lt + ss
        demanda_anual = d * DIAS_ANIO
        eoq = math.sqrt(2 * demanda_anual * costo_pedido / (costo * h)) if costo * h > 0 else 0.0
        q = math.ceil(eoq / cont) * cont if eoq > 0 else cont
        t_roja = math.ceil(ss / cont) if ss > 0 else 0
        t_reorden = math.ceil(rop / cont)
        t_amarilla = max(t_reorden - t_roja, 0)
        t_verde = q // cont
        inv_und = ss + q / 2
        inv_soles = inv_und * costo
        filas.append(dict(sku=r.sku, producto=r.producto, unidad=r.unidad, politica=r.politica,
                          ss=ss, rop=rop, eoq=eoq, q=q, cont=cont,
                          t_verde=t_verde, t_amarilla=t_amarilla, t_roja=t_roja,
                          t_total=t_verde + t_amarilla + t_roja,
                          inv_tobe_und=inv_und, inv_asis_soles=r.inv_prom_asis_soles, inv_tobe_soles=inv_soles,
                          consumo_soles=consumo_soles, dias_asis=dias_asis, dias_tobe=inv_und / d,
                          lead_time=lt))
    t = pd.DataFrame(filas)
    consumo = t["consumo_soles"].sum()
    inv_asis = t["inv_asis_soles"].sum()
    inv_tobe = t["inv_tobe_soles"].sum()
    res = dict(
        z=z,
        dias_asis=inv_asis / consumo * DIAS_ANIO,
        dias_tobe=inv_tobe / consumo * DIAS_ANIO,
        rot_asis=consumo / inv_asis,
        rot_tobe=consumo / inv_tobe if inv_tobe else float("nan"),
        inv_asis=inv_asis, inv_tobe=inv_tobe,
        capital_liberado=inv_asis - inv_tobe,
        ahorro_mantener=(inv_asis - inv_tobe) * h,
        costo_mantener_asis=inv_asis * h, costo_mantener_tobe=inv_tobe * h,
    )
    return t, res
