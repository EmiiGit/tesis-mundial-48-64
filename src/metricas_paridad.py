"""Métricas de paridad competitiva para Notebook 06.

La paridad se mide ex ante a partir de la fortaleza de los equipos. Por eso,
para un sorteo fijo no depende de los marcadores simulados: los seis pares de
cada grupo quedan determinados por su composición.

Métrica principal del manuscrito
--------------------------------
CB_1^A de Csató y Petróczy (2025). Para un grupo de cuatro equipos se suman las
win expectancies Elo del equipo más fuerte en los seis pares y se normaliza:

    CB_1^A = UCB_1^A / 3 - 1
           = promedio_grupo(2 * W_favorito - 1).

El índice pertenece a [0, 1] y un valor menor representa mayor paridad
competitiva. En el código se conserva el nombre histórico cba1_* para no romper
artefactos ya generados; conceptualmente corresponde a CB_1^A.

Métrica complementaria principal
---------------------------------
Diferencia absoluta de Elo |E_i-E_j|, siguiendo el uso de Gyimesi (2024) para
medir incertidumbre de los enfrentamientos. Menor gap implica mayor paridad.

Diagnósticos complementarios
----------------------------
- complemento intuitivo 1-CB_1^A, conservado por compatibilidad;
- versión efectiva con ventaja de anfitrión para el escenario principal;
- probabilidades W/D/L y paridad derivadas del modelo Poisson de Notebook 01;
- proporciones de gaps Elo >=200 y >=300;
- diagnósticos de J3, bombos y participación de equipos adicionales.

El escenario principal incorpora +100 Elo para Canadá, México y Estados Unidos.
Las métricas de Elo efectivo reflejan esa decisión. Las métricas de Elo base se
conservan como descripción de la fortaleza intrínseca de los equipos, independiente
de la sede; no constituye otro escenario de simulación.
"""

from __future__ import annotations

import math
from scipy.stats import t as student_t
from typing import Iterable

import numpy as np
import pandas as pd

from src.modelo_partido import (
    HOSTS_SET,
    DEFAULT_HOST_ADVANTAGE_ELO,
    HOST_ADVANTAGE_ELO_CSATO,
    calcular_lambdas_partido,
    elo_expected_score,
    obtener_elo,
    elos_efectivos,
)
from src.simulacion_grupos import construir_fixture_grupo
from src.simulacion_torneo import generar_sorteos_48, generar_sorteos_64


def _elos_efectivos(
    equipo_a: str,
    equipo_b: str,
    master: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Devuelve Elo base y Elo efectivo bajo el escenario de localía elegido."""
    elo_a = float(obtener_elo(equipo_a, master))
    elo_b = float(obtener_elo(equipo_b, master))
    elo_a_eff, elo_b_eff = elos_efectivos(
        equipo_a, equipo_b, elo_a, elo_b, host_advantage_elo
    )
    is_host_a = equipo_a in HOSTS_SET
    is_host_b = equipo_b in HOSTS_SET

    return {
        "elo_a": elo_a,
        "elo_b": elo_b,
        "elo_a_efectivo": float(elo_a_eff),
        "elo_b_efectivo": float(elo_b_eff),
        "hay_anfitrion": bool(is_host_a ^ is_host_b),
        "host_advantage_elo": host_advantage_elo,
    }


def _poisson_pmf_truncada(lam: float, tol: float = 1e-14, max_k: int = 80) -> np.ndarray:
    """PMF Poisson por recurrencia, truncada cuando la masa residual es despreciable."""
    lam = float(lam)
    if lam < 0:
        raise ValueError("lambda debe ser no negativo.")
    if max_k < 1:
        raise ValueError("max_k debe ser positivo.")

    probs = [math.exp(-lam)]
    acumulada = probs[0]
    k = 0
    while k < max_k and (1.0 - acumulada) > tol:
        k += 1
        prev = probs[-1]
        nxt = prev * lam / k if k > 0 else prev
        probs.append(nxt)
        acumulada += nxt

    arr = np.asarray(probs, dtype=float)
    if arr.sum() <= 0:
        raise ArithmeticError("No se pudo construir una PMF Poisson válida.")
    return arr


def probabilidades_resultado_poisson(
    lambda_a: float,
    lambda_b: float,
    tol: float = 1e-14,
) -> dict:
    """Calcula P(A gana), P(empate) y P(B gana) bajo Poisson independientes."""
    pa = _poisson_pmf_truncada(lambda_a, tol=tol)
    pb = _poisson_pmf_truncada(lambda_b, tol=tol)
    joint = np.outer(pa, pb)
    total = float(joint.sum())
    if total <= 0:
        raise ArithmeticError("Masa conjunta inválida.")

    p_a = float(np.tril(joint, k=-1).sum() / total)
    p_d = float(np.trace(joint) / total)
    p_b = float(np.triu(joint, k=1).sum() / total)

    s = p_a + p_d + p_b
    p_a, p_d, p_b = p_a / s, p_d / s, p_b / s
    return {
        "p_gana_a": float(p_a),
        "p_empate": float(p_d),
        "p_gana_b": float(p_b),
    }


def metricas_paridad_partido(
    equipo_a: str,
    equipo_b: str,
    master: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Calcula todas las métricas ex ante de paridad para un enfrentamiento."""
    elos = _elos_efectivos(
        equipo_a,
        equipo_b,
        master,
        host_advantage_elo=host_advantage_elo,
    )
    elo_a = elos["elo_a"]
    elo_b = elos["elo_b"]
    elo_a_eff = elos["elo_a_efectivo"]
    elo_b_eff = elos["elo_b_efectivo"]

    w_a_base = float(elo_expected_score(elo_a, elo_b))
    w_a_eff = float(elo_expected_score(elo_a_eff, elo_b_eff))

    gap_base = abs(elo_a - elo_b)
    gap_eff = abs(elo_a_eff - elo_b_eff)

    # Csató & Petróczy (2025), CB_1^A: para un grupo de cuatro equipos,
    # el índice normalizado equivale al promedio de (2*W_favorito - 1)
    # sobre sus seis enfrentamientos. Guardamos aquí la contribución de
    # cada partido al índice; 0 = máxima paridad, 1 = máxima desigualdad.
    w_fav_base = float(max(w_a_base, 1.0 - w_a_base))
    w_fav_eff = float(max(w_a_eff, 1.0 - w_a_eff))
    desequilibrio_base = 2.0 * w_fav_base - 1.0
    desequilibrio_eff = 2.0 * w_fav_eff - 1.0

    # Se conserva el complemento "paridad" por compatibilidad e interpretación:
    # paridad = 1 - desequilibrio. Ya no se presenta como métrica principal.
    paridad_base = 1.0 - desequilibrio_base
    paridad_eff = 1.0 - desequilibrio_eff

    lambda_a, lambda_b = calcular_lambdas_partido(
        equipo_a,
        equipo_b,
        master,
        host_advantage_elo=host_advantage_elo,
    )
    probs = probabilidades_resultado_poisson(lambda_a, lambda_b)
    dif_prob_victoria = abs(probs["p_gana_a"] - probs["p_gana_b"])
    paridad_prob = 1.0 - dif_prob_victoria

    return {
        **elos,
        "gap_elo_base": float(gap_base),
        "gap_elo_efectivo": float(gap_eff),
        "w_a_base": w_a_base,
        "w_favorito_base": w_fav_base,
        "desequilibrio_elo_base": float(desequilibrio_base),
        "paridad_elo_base": float(paridad_base),
        "w_a_efectiva": w_a_eff,
        "w_favorito_efectiva": w_fav_eff,
        "desequilibrio_elo_efectivo": float(desequilibrio_eff),
        "paridad_elo_efectiva": float(paridad_eff),
        "lambda_a": float(lambda_a),
        "lambda_b": float(lambda_b),
        **probs,
        "diferencia_prob_victoria_modelo": float(dif_prob_victoria),
        "paridad_prob_modelo": float(paridad_prob),
        "gap_elo_ge_200": bool(gap_base >= 200.0),
        "gap_elo_ge_300": bool(gap_base >= 300.0),
    }


def _mapa_bombos(bombos: pd.DataFrame | None) -> dict[str, int]:
    if bombos is None:
        return {}
    requeridas = {"team_name", "pot"}
    faltantes = requeridas - set(bombos.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de bombos: {sorted(faltantes)}")
    x = bombos[["team_name", "pot"]].copy()
    x["team_name"] = x["team_name"].astype(str).str.strip()
    if x["team_name"].duplicated().any():
        raise ValueError("Hay equipos duplicados en bombos.")
    return dict(zip(x["team_name"], x["pot"].astype(int)))


def _resumen_partidos(partidos: pd.DataFrame) -> dict:
    """Resumen principal de un conjunto de partidos."""
    if len(partidos) == 0:
        raise ValueError("No hay partidos para resumir.")
    return {
        "n_partidos": int(len(partidos)),
        "media_gap_elo_efectivo": float(partidos["gap_elo_efectivo"].mean()),
        "media_gap_elo_base": float(partidos["gap_elo_base"].mean()),
        "mediana_gap_elo_base": float(partidos["gap_elo_base"].median()),
        "p90_gap_elo_base": float(partidos["gap_elo_base"].quantile(0.90)),
        "media_desequilibrio_elo_base": float(partidos["desequilibrio_elo_base"].mean()),
        "media_desequilibrio_elo_efectivo": float(partidos["desequilibrio_elo_efectivo"].mean()),
        "media_paridad_elo_base": float(partidos["paridad_elo_base"].mean()),
        "mediana_paridad_elo_base": float(partidos["paridad_elo_base"].median()),
        "media_paridad_elo_efectiva": float(partidos["paridad_elo_efectiva"].mean()),
        "media_paridad_prob_modelo": float(partidos["paridad_prob_modelo"].mean()),
        "media_w_favorito_base": float(partidos["w_favorito_base"].mean()),
        "media_p_empate_modelo": float(partidos["p_empate"].mean()),
        "tasa_gap_elo_ge_200": float(partidos["gap_elo_ge_200"].mean()),
        "tasa_gap_elo_ge_300": float(partidos["gap_elo_ge_300"].mean()),
    }


def _resumir_por_columna(partidos: pd.DataFrame, columna: str) -> pd.DataFrame:
    rows = []
    for valor, sub in partidos.groupby(columna, dropna=False, sort=True):
        rows.append({columna: valor, **_resumen_partidos(sub)})
    return pd.DataFrame(rows)


def analizar_grupos_paridad(
    grupos: dict[str, list[str]],
    master: pd.DataFrame,
    formato: int,
    escenario: str,
    bombos: pd.DataFrame | None = None,
    equipos_originales_48: Iterable[str] | None = None,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Analiza la paridad de todos los partidos de fase de grupos sin simular marcadores."""
    esperado_grupos = 12 if formato == 48 else 16 if formato == 64 else None
    esperado_partidos = 72 if formato == 48 else 96 if formato == 64 else None
    if esperado_grupos is None:
        raise ValueError("formato debe ser 48 o 64.")
    if len(grupos) != esperado_grupos:
        raise ValueError(f"Se esperaban {esperado_grupos} grupos y se recibieron {len(grupos)}.")

    pot_map = _mapa_bombos(bombos)
    originales = None
    if equipos_originales_48 is not None:
        originales = {str(x).strip() for x in equipos_originales_48}

    rows = []
    for g, equipos in grupos.items():
        fixture = construir_fixture_grupo(equipos)
        for p in fixture:
            a = str(p["equipo_a"]).strip()
            b = str(p["equipo_b"]).strip()
            met = metricas_paridad_partido(
                a,
                b,
                master,
                host_advantage_elo=host_advantage_elo,
            )
            row = {
                "formato": int(formato),
                "escenario": str(escenario),
                "group": str(g),
                "jornada": int(p["jornada"]),
                "equipo_a": a,
                "equipo_b": b,
                **met,
            }

            if pot_map:
                if a not in pot_map or b not in pot_map:
                    raise ValueError(f"Falta bombo para {a} o {b}.")
                pot_a, pot_b = int(pot_map[a]), int(pot_map[b])
                row["pot_a"] = pot_a
                row["pot_b"] = pot_b
                row["pot_pair"] = f"{min(pot_a, pot_b)}-{max(pot_a, pot_b)}"

            if originales is not None:
                add_a = a not in originales
                add_b = b not in originales
                n_add = int(add_a) + int(add_b)
                row["adicional_a"] = bool(add_a)
                row["adicional_b"] = bool(add_b)
                row["n_adicionales_partido"] = n_add
                row["involucra_adicional"] = bool(n_add > 0)
                row["tipo_origen_partido"] = (
                    "original-original" if n_add == 0
                    else "original-adicional" if n_add == 1
                    else "adicional-adicional"
                )

            rows.append(row)

    partidos = pd.DataFrame(rows)
    if len(partidos) != esperado_partidos:
        raise AssertionError(
            f"El formato {formato} debe producir {esperado_partidos} partidos; produjo {len(partidos)}."
        )

    resumen = {
        "formato": int(formato),
        "escenario": str(escenario),
        "host_advantage_elo": float(host_advantage_elo),
        **_resumen_partidos(partidos),
    }
    # Como todos los grupos tienen cuatro equipos y contienen los seis pares,
    # la media sobre todos los partidos coincide con el promedio de CB_1^A
    # entre grupos (Csató & Petróczy, 2025).
    resumen["cba1_elo_base"] = resumen["media_desequilibrio_elo_base"]
    resumen["cba1_elo_efectivo"] = resumen["media_desequilibrio_elo_efectivo"]

    # La Jornada 3 es especialmente relevante porque los incentivos de N04-N05
    # se evalúan justo antes de esos encuentros.
    sub_j3 = partidos.loc[partidos["jornada"] == 3]
    resumen.update({
        "media_gap_elo_base_j3": float(sub_j3["gap_elo_base"].mean()),
        "media_desequilibrio_elo_base_j3": float(sub_j3["desequilibrio_elo_base"].mean()),
        "media_paridad_elo_base_j3": float(sub_j3["paridad_elo_base"].mean()),
        "media_paridad_prob_modelo_j3": float(sub_j3["paridad_prob_modelo"].mean()),
        "tasa_gap_elo_ge_300_j3": float(sub_j3["gap_elo_ge_300"].mean()),
    })

    if "involucra_adicional" in partidos.columns:
        solo_originales = partidos.loc[~partidos["involucra_adicional"]]
        con_adicional = partidos.loc[partidos["involucra_adicional"]]
        if len(solo_originales):
            resumen.update({
                "media_gap_elo_base_original_original": float(solo_originales["gap_elo_base"].mean()),
                "media_desequilibrio_elo_base_original_original": float(solo_originales["desequilibrio_elo_base"].mean()),
                "media_paridad_elo_base_original_original": float(solo_originales["paridad_elo_base"].mean()),
            })
        if len(con_adicional):
            resumen.update({
                "media_gap_elo_base_involucra_adicional": float(con_adicional["gap_elo_base"].mean()),
                "media_desequilibrio_elo_base_involucra_adicional": float(con_adicional["desequilibrio_elo_base"].mean()),
                "media_paridad_elo_base_involucra_adicional": float(con_adicional["paridad_elo_base"].mean()),
                "tasa_gap_elo_ge_300_involucra_adicional": float(con_adicional["gap_elo_ge_300"].mean()),
            })

    por_jornada = _resumir_por_columna(partidos, "jornada")
    por_bombo = (
        _resumir_por_columna(partidos, "pot_pair")
        if "pot_pair" in partidos.columns
        else pd.DataFrame()
    )
    por_origen = (
        _resumir_por_columna(partidos, "tipo_origen_partido")
        if "tipo_origen_partido" in partidos.columns
        else pd.DataFrame()
    )

    return {
        "partidos": partidos,
        "resumen": resumen,
        "por_jornada": por_jornada,
        "por_bombo": por_bombo,
        "por_origen": por_origen,
    }


def validar_invariantes_paridad(analisis: dict, formato: int) -> None:
    """Chequeos estructurales, de rango y simetría."""
    pa = analisis["partidos"]
    esperado = 72 if formato == 48 else 96
    assert len(pa) == esperado
    assert set(pa["jornada"]) == {1, 2, 3}
    assert pa.groupby("jornada").size().to_dict() == (
        {1: 24, 2: 24, 3: 24} if formato == 48
        else {1: 32, 2: 32, 3: 32}
    )
    assert (pa["gap_elo_base"] >= 0).all()
    assert (pa["gap_elo_efectivo"] >= 0).all()
    for col in [
        "w_a_base", "w_favorito_base", "desequilibrio_elo_base", "paridad_elo_base",
        "w_a_efectiva", "w_favorito_efectiva", "desequilibrio_elo_efectivo", "paridad_elo_efectiva",
        "p_gana_a", "p_empate", "p_gana_b", "paridad_prob_modelo",
    ]:
        assert pa[col].between(0, 1, inclusive="both").all(), col
    assert np.allclose(
        pa["p_gana_a"] + pa["p_empate"] + pa["p_gana_b"],
        1.0,
        atol=1e-10,
    )
    assert np.allclose(
        pa["desequilibrio_elo_base"],
        2.0 * np.abs(pa["w_a_base"] - 0.5),
        atol=1e-12,
    )
    assert np.allclose(
        pa["paridad_elo_base"],
        1.0 - pa["desequilibrio_elo_base"],
        atol=1e-12,
    )

    # Validación explícita de la definición publicada de CB_1^A:
    # cada grupo de cuatro contiene sus seis pares y el promedio del
    # desequilibrio de esos seis pares es el CB_1^A del grupo.
    por_grupo = pa.groupby("group")["desequilibrio_elo_base"].agg(["size", "mean"])
    assert (por_grupo["size"] == 6).all()
    cb1a_promedio_grupos = float(por_grupo["mean"].mean())
    assert np.isclose(
        cb1a_promedio_grupos,
        float(analisis["resumen"]["cba1_elo_base"]),
        atol=1e-12,
    )
    assert np.allclose(
        pa["paridad_prob_modelo"],
        1.0 - np.abs(pa["p_gana_a"] - pa["p_gana_b"]),
        atol=1e-12,
    )
    assert (pa["w_favorito_base"] >= 0.5).all()
    assert (pa["w_favorito_efectiva"] >= 0.5).all()


_METRICAS_PARIDAD_DEFAULT = [
    "cba1_elo_base",
    "cba1_elo_efectivo",
    "media_gap_elo_efectivo",
    "media_gap_elo_base",
    "mediana_gap_elo_base",
    "p90_gap_elo_base",
    "media_paridad_elo_base",
    "media_paridad_elo_efectiva",
    "media_paridad_prob_modelo",
    "media_w_favorito_base",
    "tasa_gap_elo_ge_200",
    "tasa_gap_elo_ge_300",
    "media_gap_elo_base_j3",
    "media_desequilibrio_elo_base_j3",
    "media_paridad_elo_base_j3",
    "media_paridad_prob_modelo_j3",
    "tasa_gap_elo_ge_300_j3",
]


def ejecutar_sorteos_paridad_48(
    bombos: pd.DataFrame,
    master: pd.DataFrame,
    n_sorteos: int,
    seed_sorteos: int,
    escenario: str = "48_redraw_estructural",
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> pd.DataFrame:
    """Genera redraws 48 y calcula paridad. No simula resultados deportivos."""
    sorteos = generar_sorteos_48(
        bombos,
        n_sorteos=n_sorteos,
        seed=seed_sorteos,
    )
    rows = []
    for s in sorteos:
        a = analizar_grupos_paridad(
            s["grupos"],
            master,
            formato=48,
            escenario=escenario,
            bombos=bombos,
            host_advantage_elo=host_advantage_elo,
        )
        validar_invariantes_paridad(a, 48)
        rows.append({
            "sorteo_id": s["sorteo_id"],
            "seed_sorteo": s["seed_sorteo"],
            "sampler": s.get("sampler"),
            "mcmc_steps": s.get("mcmc_steps"),
            "mcmc_acceptance_rate": s.get("mcmc_acceptance_rate"),
            "host_advantage_elo": float(host_advantage_elo),
            **a["resumen"],
        })
    return pd.DataFrame(rows)


def ejecutar_sorteos_paridad_64(
    bombos: pd.DataFrame,
    master: pd.DataFrame,
    equipos_originales_48: Iterable[str],
    n_sorteos: int,
    seed_sorteos: int,
    escenario: str,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> pd.DataFrame:
    """Genera sorteos 64 y calcula paridad. No simula resultados deportivos."""
    sorteos = generar_sorteos_64(
        bombos,
        n_sorteos=n_sorteos,
        seed=seed_sorteos,
    )
    rows = []
    for s in sorteos:
        a = analizar_grupos_paridad(
            s["grupos"],
            master,
            formato=64,
            escenario=escenario,
            bombos=bombos,
            equipos_originales_48=equipos_originales_48,
            host_advantage_elo=host_advantage_elo,
        )
        validar_invariantes_paridad(a, 64)
        rows.append({
            "sorteo_id": s["sorteo_id"],
            "seed_sorteo": s["seed_sorteo"],
            "sampler": s.get("sampler"),
            "mcmc_steps": s.get("mcmc_steps"),
            "mcmc_acceptance_rate": s.get("mcmc_acceptance_rate"),
            "host_advantage_elo": float(host_advantage_elo),
            **a["resumen"],
        })
    return pd.DataFrame(rows)


def resumir_sorteos_paridad(
    corridas: pd.DataFrame,
    metricas: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Media, SE e IC95 entre sorteos independientes."""
    if "sorteo_id" not in corridas.columns:
        raise KeyError("Las corridas deben contener sorteo_id.")
    if metricas is None:
        metricas = _METRICAS_PARIDAD_DEFAULT
    metricas = list(metricas)
    faltantes = [m for m in metricas if m not in corridas.columns]
    if faltantes:
        raise KeyError(f"Faltan métricas de paridad: {faltantes}")

    n = int(corridas["sorteo_id"].nunique())
    if n != len(corridas):
        raise ValueError(
            "Para paridad debe haber una fila por sorteo: no se requieren torneos internos."
        )

    rows = []
    for m in metricas:
        x = pd.to_numeric(corridas[m], errors="raise")
        media = float(x.mean())
        se = float(x.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan")
        rows.append({
            "metrica": m,
            "n_sorteos": n,
            "estimacion": media,
            "error_estandar": se,
            "ic95_inf": media - student_t.ppf(.975, n-1) * se if n > 1 else float("nan"),
            "ic95_sup": media + student_t.ppf(.975, n-1) * se if n > 1 else float("nan"),
            "unidad_independiente": "sorteo",
        })
    return pd.DataFrame(rows)

