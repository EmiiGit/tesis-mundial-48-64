"""Dependencia intergrupal y oportunidades de colusion para Notebook 05."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.metricas_incentivos import (
    _detalles_posicion_por_puntos,
    _diagnosticar_escenarios_48_por_puntos,
)


def escenarios_clasificacion_j3(tabla, equipo, partidos_j3, formato, contexto=None):
    """Clasificacion conservadora en los 9 patrones W/D/L de J3."""
    if formato == 48:
        if contexto is None:
            raise ValueError("El formato 48 requiere contexto cronologico de J3.")
        return _diagnosticar_escenarios_48_por_puntos(
            tabla, equipo, partidos_j3, contexto
        ).copy()
    if formato != 64:
        raise ValueError("formato debe ser 48 o 64")
    d = _detalles_posicion_por_puntos(tabla, equipo, partidos_j3).copy()
    d["estado_escenario"] = np.where(
        d["top2_seguro_en_escenario"], "clasifica_seguro",
        np.where(d["top2_imposible_en_escenario"], "eliminado_seguro", "incierto_desempate")
    )
    d["depende_intergrupal"] = False
    d["depende_desempate"] = d["estado_escenario"].eq("incierto_desempate")
    return d


def medir_dependencia_intergrupal_equipo(tabla, equipo, partidos_j3, formato, contexto=None):
    """Indicador y severidad de dependencia intergrupal a nivel equipo."""
    d = escenarios_clasificacion_j3(tabla, equipo, partidos_j3, formato, contexto)
    if formato == 64:
        n_dep = 0
        n_prev = 0
        n_future = 0
    else:
        n_dep = int(d["depende_intergrupal"].sum())
        n_prev = int(contexto["cantidad_grupos_finalizados_antes"])
        n_future = 12 - n_prev - 1
    return {
        "n_escenarios_j3": int(len(d)),
        "n_escenarios_dependencia_intergrupal": int(n_dep),
        "fraccion_escenarios_dependencia_intergrupal": float(n_dep / len(d)),
        "dependencia_intergrupal": bool(n_dep > 0),
        "grupos_finalizados_antes": n_prev,
        "grupos_futuros": n_future,
    }


def analizar_dependencia_intergrupal(torneo, formato, escenario):
    """Metrica formal de dependencia intergrupal para un torneo."""
    if formato == 48 and "contextos_jornada3" not in torneo:
        raise KeyError("El torneo 48 requiere contextos_jornada3")
    equipos = []
    partidos_out = []
    for g, res in torneo["resultados_grupos"].items():
        tabla = res["snapshots"]["tabla_pre_jornada_3"]
        partidos = res["partidos_por_jornada"][3]
        ctx = torneo["contextos_jornada3"][g] if formato == 48 else None
        flags = {}
        for p in partidos:
            for eq, rival in [(str(p["equipo_a"]), str(p["equipo_b"])), (str(p["equipo_b"]), str(p["equipo_a"]))]:
                info = medir_dependencia_intergrupal_equipo(tabla, eq, partidos, formato, ctx)
                flags[eq] = info["dependencia_intergrupal"]
                equipos.append({
                    "formato": formato,
                    "escenario": escenario,
                    "group": str(g),
                    "bloque_cierre": int(ctx["bloque_cierre"]) if ctx else None,
                    "equipo": eq,
                    "rival": rival,
                    **info,
                })
        for p in partidos:
            a, b = str(p["equipo_a"]), str(p["equipo_b"])
            n = int(flags[a]) + int(flags[b])
            partidos_out.append({
                "formato": formato,
                "escenario": escenario,
                "group": str(g),
                "bloque_cierre": int(ctx["bloque_cierre"]) if ctx else None,
                "equipo_a": a,
                "equipo_b": b,
                "n_equipos_dependencia_intergrupal": n,
                "partido_con_dependencia_intergrupal": n > 0,
            })
    eq = pd.DataFrame(equipos)
    pa = pd.DataFrame(partidos_out)
    n_eq, n_pa = len(eq), len(pa)
    summary = {
        "formato": formato,
        "escenario": escenario,
        "n_equipos_j3": n_eq,
        "n_partidos_j3": n_pa,
        "n_equipos_dependencia_intergrupal": int(eq["dependencia_intergrupal"].sum()),
        "tasa_equipos_dependencia_intergrupal": float(eq["dependencia_intergrupal"].mean()),
        "media_fraccion_escenarios_dependencia_intergrupal": float(eq["fraccion_escenarios_dependencia_intergrupal"].mean()),
        "n_partidos_con_dependencia_intergrupal": int(pa["partido_con_dependencia_intergrupal"].sum()),
        "tasa_partidos_con_dependencia_intergrupal": float(pa["partido_con_dependencia_intergrupal"].mean()),
    }
    return {"equipos": eq, "partidos": pa, "resumen": summary}


def detalle_colusion_partido(tabla, partidos_j3, idx_partido, formato, contexto=None):
    """9 escenarios de un partido y del otro partido simultaneo de su grupo."""
    p = partidos_j3[idx_partido]
    a, b = str(p["equipo_a"]), str(p["equipo_b"])
    da = escenarios_clasificacion_j3(tabla, a, partidos_j3, formato, contexto)
    db = escenarios_clasificacion_j3(tabla, b, partidos_j3, formato, contexto)
    d = da[["escenario_j3", "resultado_propio", "resultado_otro_partido_grupo", "estado_escenario"]].merge(
        db[["escenario_j3", "estado_escenario"]],
        on="escenario_j3", validate="one_to_one", suffixes=("_a", "_b")
    ).rename(columns={
        "resultado_propio": "resultado_partido_desde_a",
        "resultado_otro_partido_grupo": "resultado_otro_partido",
        "estado_escenario_a": "estado_a",
        "estado_escenario_b": "estado_b",
    })
    rows = []
    for other, sub in d.groupby("resultado_otro_partido", sort=False):
        for r in sub.itertuples(index=False):
            alternatives = sub[sub["resultado_partido_desde_a"] != r.resultado_partido_desde_a]
            both_q = r.estado_a == "clasifica_seguro" and r.estado_b == "clasifica_seguro"
            risk_a = bool((alternatives["estado_a"] != "clasifica_seguro").any())
            risk_b = bool((alternatives["estado_b"] != "clasifica_seguro").any())
            rows.append({
                "escenario_j3": int(r.escenario_j3),
                "equipo_a": a,
                "equipo_b": b,
                "resultado_partido_desde_a": str(r.resultado_partido_desde_a),
                "resultado_otro_partido": str(other),
                "estado_a": str(r.estado_a),
                "estado_b": str(r.estado_b),
                "ambos_clasifican_seguro": both_q,
                "a_tiene_alternativa_peor": risk_a,
                "b_tiene_alternativa_peor": risk_b,
                "resultado_mutuamente_beneficioso_estricto": bool(both_q and risk_a and risk_b),
            })
    return pd.DataFrame(rows)


def evaluar_colusion_partido(tabla, partidos_j3, idx_partido, formato, contexto=None):
    """Oportunidad de colusion respecto de clasificar a R32.

    La oportunidad es condicional al resultado cualitativo del otro partido
    simultaneo: basta que exista al menos un contexto W/D/L en el que un
    resultado de este partido asegure la clasificacion de ambos equipos y
    ambos tengan alguna alternativa clasificatoria peor.
    """
    d = detalle_colusion_partido(tabla, partidos_j3, idx_partido, formato, contexto)
    strict = d[d["resultado_mutuamente_beneficioso_estricto"]]
    # Misma definición secundaria de la versión original: existe UN resultado
    # propio que satisface la condición estricta en TODOS los contextos del otro
    # partido. No confundir existe-r/para-todo-s con para-todo-s/existe-r.
    robust = [result for result, sub in d.groupby("resultado_partido_desde_a")
              if len(sub) == 3 and sub["resultado_mutuamente_beneficioso_estricto"].all()]
    nctx = int(strict["resultado_otro_partido"].nunique()) if len(strict) else 0
    return {
        "equipo_a": str(d["equipo_a"].iloc[0]),
        "equipo_b": str(d["equipo_b"].iloc[0]),
        "colusion_condicional_estricta": bool(len(strict) > 0),
        "colusion_robusta_ex_ante": bool(robust),
        "resultados_robustos_ex_ante": ",".join(robust),
        "n_contextos_otro_partido_con_colusion": nctx,
        "fraccion_contextos_otro_partido_con_colusion": float(nctx / 3),
        "n_resultados_contextuales_mutuamente_beneficiosos": int(len(strict)),
        "resultados_mutuamente_beneficiosos": ",".join(sorted(strict["resultado_partido_desde_a"].unique())) if len(strict) else "",
        "detalle": d,
    }


def analizar_colusion(torneo, formato, escenario):
    """Metrica de oportunidades de colusion para todos los partidos de J3."""
    partidos_rows = []
    detail_rows = []
    for g, res in torneo["resultados_grupos"].items():
        tabla = res["snapshots"]["tabla_pre_jornada_3"]
        partidos = res["partidos_por_jornada"][3]
        ctx = torneo["contextos_jornada3"][g] if formato == 48 else None
        for idx in range(2):
            info = evaluar_colusion_partido(tabla, partidos, idx, formato, ctx)
            detail = info.pop("detalle").assign(
                formato=formato, escenario=escenario, group=str(g), partido_idx_j3=idx + 1
            )
            detail_rows.append(detail)
            partidos_rows.append({
                "formato": formato,
                "escenario": escenario,
                "group": str(g),
                "bloque_cierre": int(ctx["bloque_cierre"]) if ctx else None,
                "partido_idx_j3": idx + 1,
                **info,
            })
    pa = pd.DataFrame(partidos_rows)
    detail = pd.concat(detail_rows, ignore_index=True)
    n = len(pa)
    summary = {
        "formato": formato,
        "escenario": escenario,
        "n_partidos_j3": n,
        "n_partidos_colusion_condicional_estricta": int(pa["colusion_condicional_estricta"].sum()),
        "tasa_partidos_colusion_condicional_estricta": float(pa["colusion_condicional_estricta"].mean()),
        "n_partidos_colusion_robusta_ex_ante": int(pa["colusion_robusta_ex_ante"].sum()),
        "tasa_partidos_colusion_robusta_ex_ante": float(pa["colusion_robusta_ex_ante"].mean()),
        "media_fraccion_contextos_otro_partido_con_colusion": float(pa["fraccion_contextos_otro_partido_con_colusion"].mean()),
        "n_resultados_contextuales_mutuamente_beneficiosos": int(pa["n_resultados_contextuales_mutuamente_beneficiosos"].sum()),
    }
    return {"partidos": pa, "detalle_escenarios": detail, "resumen": summary}


def analizar_torneo_n05(torneo, formato, escenario):
    dep = analizar_dependencia_intergrupal(torneo, formato, escenario)
    col = analizar_colusion(torneo, formato, escenario)
    summary = dict(dep["resumen"])
    summary.update({k: v for k, v in col["resumen"].items() if k not in {"formato", "escenario", "n_partidos_j3"}})
    return {"dependencia": dep, "colusion": col, "resumen": summary}


def validar_invariantes_n05(analisis, formato):
    """Invariantes de rango, implicacion y control negativo del formato 64."""
    r = analisis["resumen"]
    for k, v in r.items():
        if k.startswith("tasa_") or k.startswith("media_fraccion_"):
            assert 0 <= float(v) <= 1, (k, v)
    dep = analisis["dependencia"]["equipos"]
    col = analisis["colusion"]["partidos"]
    assert dep["n_escenarios_j3"].eq(9).all()
    assert dep["n_escenarios_dependencia_intergrupal"].between(0, 9).all()
    assert col["n_contextos_otro_partido_con_colusion"].between(0, 3).all()
    assert (~col["colusion_robusta_ex_ante"] | col["colusion_condicional_estricta"]).all()
    if formato == 64:
        assert not dep["dependencia_intergrupal"].any()
        assert r["tasa_equipos_dependencia_intergrupal"] == 0
        assert r["tasa_partidos_con_dependencia_intergrupal"] == 0

