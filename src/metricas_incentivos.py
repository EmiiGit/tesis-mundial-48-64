"""Métricas de incentivos antes de la Jornada 3 para la tesis Mundial 48 vs 64."""
from __future__ import annotations
from dataclasses import dataclass
import math
from scipy.stats import t as student_t
from typing import Iterable
import numpy as np
import pandas as pd

from src.modelo_partido import HOSTS_SET, DEFAULT_HOST_ADVANTAGE_ELO, elo_expected_score, obtener_elo, elos_efectivos
from src.simulacion_torneo import generar_sorteos_48, generar_sorteos_64, simular_formato_48, simular_formato_64


@dataclass(frozen=True)
class CotasPosicion:
    mejor_posicion: int
    peor_posicion: int
    top2_asegurado: bool
    top2_imposible: bool
    top3_asegurado: bool
    top3_imposible: bool
    primer_puesto_asegurado: bool


def _validar_tabla(tabla: pd.DataFrame) -> pd.DataFrame:
    req = {"equipo", "PJ", "PTS"}
    if req - set(tabla.columns):
        raise KeyError(f"Faltan columnas pre-J3: {sorted(req-set(tabla.columns))}")
    if len(tabla) != 4 or tabla["equipo"].nunique() != 4:
        raise ValueError("La tabla pre-J3 debe tener 4 equipos únicos.")
    if not (tabla["PJ"].astype(int) == 2).all():
        raise ValueError("Se requiere el snapshot después de dos jornadas.")
    return tabla.copy()


def _escenarios_puntos_j3(tabla: pd.DataFrame, partidos_j3: list[dict]) -> list[dict[str, int]]:
    """Enumera los 9 patrones W/D/L de los dos partidos simultáneos de J3."""
    tabla = _validar_tabla(tabla)
    if len(partidos_j3) != 2:
        raise ValueError("J3 debe contener exactamente dos partidos.")
    equipos_fixture = []
    for p in partidos_j3:
        equipos_fixture += [str(p["equipo_a"]).strip(), str(p["equipo_b"]).strip()]
    if len(equipos_fixture) != 4 or set(equipos_fixture) != set(tabla["equipo"].astype(str)):
        raise ValueError("Los dos partidos de J3 deben cubrir los cuatro equipos.")
    base = {str(r.equipo): int(r.PTS) for r in tabla[["equipo", "PTS"]].itertuples(index=False)}
    reparto = ((3, 0), (1, 1), (0, 3))
    out = []
    for r1 in reparto:
        for r2 in reparto:
            final = dict(base)
            for p, (pa, pb) in zip(partidos_j3, (r1, r2)):
                a, b = str(p["equipo_a"]).strip(), str(p["equipo_b"]).strip()
                final[a] += pa
                final[b] += pb
            out.append(final)
    return out




def _etiquetas_escenarios_j3_por_equipo(
    equipo: str,
    partidos_j3: list[dict],
) -> list[dict]:
    """Etiqueta los 9 escenarios conjuntos desde la perspectiva de un equipo.

    resultado_propio usa W/D/L para el partido del equipo.
    resultado_otro_partido_grupo usa A/D/B: gana equipo_a, empate,
    o gana equipo_b del otro partido simultáneo del mismo grupo.
    """
    equipo = str(equipo).strip()
    if len(partidos_j3) != 2:
        raise ValueError("J3 debe contener exactamente dos partidos.")

    partidos = []
    for p in partidos_j3:
        a, b = str(p["equipo_a"]).strip(), str(p["equipo_b"]).strip()
        partidos.append((a, b))

    propios = [i for i, (a, b) in enumerate(partidos) if equipo in {a, b}]
    if len(propios) != 1:
        raise ValueError(f"El equipo '{equipo}' debe aparecer exactamente en un partido de J3.")
    idx_propio = propios[0]
    idx_otro = 1 - idx_propio

    reparto = ((3, 0), (1, 1), (0, 3))
    filas = []
    for r1 in reparto:
        for r2 in reparto:
            resultados = (r1, r2)

            a_prop, b_prop = partidos[idx_propio]
            r_prop = resultados[idx_propio]
            puntos_propios = r_prop[0] if equipo == a_prop else r_prop[1]
            resultado_propio = {3: "W", 1: "D", 0: "L"}[int(puntos_propios)]

            r_otro = resultados[idx_otro]
            if r_otro == (3, 0):
                resultado_otro = "A"
            elif r_otro == (1, 1):
                resultado_otro = "D"
            elif r_otro == (0, 3):
                resultado_otro = "B"
            else:
                raise AssertionError("Reparto de puntos J3 inesperado.")

            filas.append({
                "resultado_propio": resultado_propio,
                "resultado_otro_partido_grupo": resultado_otro,
            })
    if len(filas) != 9:
        raise AssertionError("Deben generarse exactamente 9 etiquetas de escenarios J3.")
    return filas



def diagnosticar_dependencias_intragrupo_desde_escenarios(
    escenarios: pd.DataFrame,
) -> dict:
    """Descompone qué partido de J3 puede modificar la situación competitiva.

    La dependencia general detecta cambios entre Q, E o U al variar un resultado
    manteniendo fijo el otro. La versión robusta exige el contraste más fuerte:
    clasificación segura frente a eliminación segura.
    """
    requeridas = {
        "resultado_propio",
        "resultado_otro_partido_grupo",
        "estado_escenario",
    }
    faltantes = requeridas - set(escenarios.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas para dependencia intragrupal: {sorted(faltantes)}")
    if len(escenarios) != 9:
        raise ValueError("El diagnóstico intragrupal requiere los 9 escenarios W/D/L x W/D/L.")

    def firma(estado: str) -> str:
        if estado == "clasifica_seguro":
            return "Q"
        if estado == "eliminado_seguro":
            return "E"
        return "U"

    d = escenarios.copy()
    d["_firma"] = d["estado_escenario"].map(firma)

    propio_robusto = False
    propio_sensible = False
    for _, sub in d.groupby("resultado_otro_partido_grupo", sort=False):
        firmas = set(sub["_firma"])
        propio_robusto |= {"Q", "E"}.issubset(firmas)
        propio_sensible |= len(firmas) > 1

    otro_robusto = False
    otro_sensible = False
    for _, sub in d.groupby("resultado_propio", sort=False):
        firmas = set(sub["_firma"])
        otro_robusto |= {"Q", "E"}.issubset(firmas)
        otro_sensible |= len(firmas) > 1

    return {
        "depende_resultado_propio": bool(propio_sensible),
        "depende_otro_partido_grupo": bool(otro_sensible),
        "depende_ambos_partidos_intragrupo": bool(propio_sensible and otro_sensible),
        "depende_resultado_propio_robusto": bool(propio_robusto),
        "depende_otro_partido_grupo_robusto": bool(otro_robusto),
        "depende_ambos_partidos_intragrupo_robusto": bool(propio_robusto and otro_robusto),
        "sensibilidad_resultado_propio": bool(propio_sensible),
        "sensibilidad_otro_partido_grupo": bool(otro_sensible),
    }

def _detalles_posicion_por_puntos(
    tabla: pd.DataFrame,
    equipo: str,
    partidos_j3: list[dict],
) -> pd.DataFrame:
    """Detalle de cotas por puntos para los 9 escenarios conjuntos de J3."""
    tabla = _validar_tabla(tabla)
    equipo = str(equipo).strip()
    finales = _escenarios_puntos_j3(tabla, partidos_j3)
    etiquetas = _etiquetas_escenarios_j3_por_equipo(equipo, partidos_j3)
    if len(finales) != len(etiquetas):
        raise AssertionError("Escenarios de puntos y etiquetas J3 desalineados.")

    filas = []
    for idx, (final, etiq) in enumerate(zip(finales, etiquetas), start=1):
        pi = final[equipo]
        otros = [v for e, v in final.items() if e != equipo]
        mejor = 1 + sum(v > pi for v in otros)
        peor = 1 + sum(v >= pi for v in otros)
        filas.append({
            "escenario_j3": idx,
            **etiq,
            "PTS_final": int(pi),
            "mejor_posicion": int(mejor),
            "peor_posicion": int(peor),
            "ambiguedad_desempate_top2": bool(mejor <= 2 < peor),
            "ambiguedad_desempate_top3": bool(mejor <= 3 < peor),
            "top2_seguro_en_escenario": bool(peor <= 2),
            "top2_imposible_en_escenario": bool(mejor > 2),
            "top3_seguro_en_escenario": bool(peor <= 3),
            "top3_imposible_en_escenario": bool(mejor > 3),
        })
    return pd.DataFrame(filas)

def diagnosticar_ambiguedad_desempate(
    tabla: pd.DataFrame,
    equipo: str,
    partidos_j3: list[dict],
) -> dict:
    """Cuantifica la incertidumbre que proviene de empates en puntos."""
    d = _detalles_posicion_por_puntos(tabla, equipo, partidos_j3)
    return {
        "n_escenarios_j3_ambiguos_top2": int(d["ambiguedad_desempate_top2"].sum()),
        "n_escenarios_j3_ambiguos_top3": int(d["ambiguedad_desempate_top3"].sum()),
        "hay_ambiguedad_desempate_top2": bool(d["ambiguedad_desempate_top2"].any()),
        "hay_ambiguedad_desempate_top3": bool(d["ambiguedad_desempate_top3"].any()),
    }





def diagnosticar_fuentes_competitividad_64(
    tabla: pd.DataFrame,
    equipo: str,
    partidos_j3: list[dict],
) -> dict:
    """Separa fuentes de competitividad en 64, donde sólo importa el propio grupo."""
    d = _detalles_posicion_por_puntos(tabla, equipo, partidos_j3).copy()
    d["estado_escenario"] = np.where(
        d["top2_seguro_en_escenario"], "clasifica_seguro",
        np.where(d["top2_imposible_en_escenario"], "eliminado_seguro", "incierto_desempate")
    )
    q = int((d["estado_escenario"] == "clasifica_seguro").sum())
    e = int((d["estado_escenario"] == "eliminado_seguro").sum())
    t = int((d["estado_escenario"] == "incierto_desempate").sum())

    robusto = q > 0 and e > 0
    sensible_tie = t > 0
    solo_tie = (not robusto) and sensible_tie
    intra = diagnosticar_dependencias_intragrupo_desde_escenarios(d)

    if robusto:
        categoria = "competitivo_robusto_por_j3"
    elif solo_tie:
        categoria = "competitivo_solo_por_desempates"
    else:
        categoria = "sin_incertidumbre_diagnostica"

    return {
        "n_escenarios_clasifica_seguro": q,
        "n_escenarios_eliminado_seguro": e,
        "n_escenarios_inciertos_desempate": t,
        "n_escenarios_inciertos_intergrupal": 0,
        "competitividad_robusta_por_j3": bool(robusto),
        "dependencia_intergrupal_en_algun_escenario": False,
        "sensibilidad_desempate_en_algun_escenario": bool(sensible_tie),
        "competitivo_solo_por_desempates": bool(solo_tie),
        **intra,
        "categoria_diagnostica_competitividad": categoria,
    }

def _diagnosticar_escenarios_48_por_puntos(
    tabla: pd.DataFrame,
    equipo: str,
    partidos_j3: list[dict],
    contexto: dict,
) -> pd.DataFrame:
    """Clasifica cada patrón W/D/L usando sólo la información disponible al comenzar J3."""
    d = _detalles_posicion_por_puntos(tabla, equipo, partidos_j3).copy()
    terceros = contexto["terceros_conocidos_antes"]
    pts_prev = [] if terceros is None or len(terceros) == 0 else [int(x) for x in terceros["PTS"]]
    n_prev = int(contexto["cantidad_grupos_finalizados_antes"])
    if len(pts_prev) != n_prev:
        raise ValueError("Terceros conocidos inconsistente con la cronología.")
    futuros = 12 - n_prev - 1
    if futuros < 0:
        raise ValueError("Cantidad de grupos futuros inválida.")

    filas = []
    for r in d.itertuples(index=False):
        resultados_posibles = set()
        fuente_externa = False
        fuente_desempate = False

        for posicion in range(int(r.mejor_posicion), int(r.peor_posicion) + 1):
            if posicion <= 2:
                resultados_posibles.add("Q")
                continue
            if posicion >= 4:
                resultados_posibles.add("E")
                continue

            puntos = int(r.PTS_final)
            estrictamente_superiores = sum(x > puntos for x in pts_prev)
            empatados = sum(x == puntos for x in pts_prev)

            if estrictamente_superiores >= 8:
                resultados_posibles.add("E")
            elif estrictamente_superiores + empatados + futuros <= 7:
                resultados_posibles.add("Q")
            else:
                resultados_posibles.update({"Q", "E"})
                if futuros > 0:
                    fuente_externa = True
                if empatados > 0:
                    fuente_desempate = True

        if len(resultados_posibles) > 1 and int(r.mejor_posicion) != int(r.peor_posicion):
            fuente_desempate = True

        if resultados_posibles == {"Q"}:
            estado_escenario = "clasifica_seguro"
        elif resultados_posibles == {"E"}:
            estado_escenario = "eliminado_seguro"
        elif fuente_externa and fuente_desempate:
            estado_escenario = "incierto_intergrupal_y_desempate"
        elif fuente_externa:
            estado_escenario = "incierto_intergrupal"
        elif fuente_desempate:
            estado_escenario = "incierto_desempate"
        else:
            estado_escenario = "incierto_conservador"

        filas.append({
            "escenario_j3": int(r.escenario_j3),
            "resultado_propio": str(r.resultado_propio),
            "resultado_otro_partido_grupo": str(r.resultado_otro_partido_grupo),
            "PTS_final": int(r.PTS_final),
            "mejor_posicion": int(r.mejor_posicion),
            "peor_posicion": int(r.peor_posicion),
            "estado_escenario": estado_escenario,
            "puede_clasificar": "Q" in resultados_posibles,
            "puede_quedar_eliminado": "E" in resultados_posibles,
            "depende_intergrupal": bool(fuente_externa),
            "depende_desempate": bool(fuente_desempate),
        })
    return pd.DataFrame(filas)


def diagnosticar_fuentes_competitividad_48(
    tabla: pd.DataFrame,
    equipo: str,
    partidos_j3: list[dict],
    contexto: dict,
) -> dict:
    """Distingue resultado propio, otro partido del grupo, otros grupos y desempates."""
    d = _diagnosticar_escenarios_48_por_puntos(tabla, equipo, partidos_j3, contexto)
    q = int((d["estado_escenario"] == "clasifica_seguro").sum())
    e = int((d["estado_escenario"] == "eliminado_seguro").sum())
    ext = int(d["depende_intergrupal"].sum())
    tie = int(d["depende_desempate"].sum())

    robusto = q > 0 and e > 0
    tiene_ext = ext > 0
    tiene_tie = tie > 0
    solo_tie = (not robusto) and (not tiene_ext) and tiene_tie
    intra = diagnosticar_dependencias_intragrupo_desde_escenarios(d)

    if robusto:
        categoria = "competitivo_robusto_por_j3"
    elif tiene_ext:
        categoria = "competitivo_con_dependencia_intergrupal"
    elif solo_tie:
        categoria = "competitivo_solo_por_desempates"
    elif tiene_tie:
        categoria = "competitivo_sensible_a_desempates"
    else:
        categoria = "competitivo_incierto_conservador"

    return {
        "n_escenarios_clasifica_seguro": q,
        "n_escenarios_eliminado_seguro": e,
        "n_escenarios_inciertos_desempate": tie,
        "n_escenarios_inciertos_intergrupal": ext,
        "competitividad_robusta_por_j3": bool(robusto),
        "dependencia_intergrupal_en_algun_escenario": bool(tiene_ext),
        "sensibilidad_desempate_en_algun_escenario": bool(tiene_tie),
        "competitivo_solo_por_desempates": bool(solo_tie),
        **intra,
        "categoria_diagnostica_competitividad": categoria,
    }

def cotas_posicion_por_puntos(tabla: pd.DataFrame, equipo: str, partidos_j3: list[dict]) -> CotasPosicion:
    """
    Cotas conservadoras enumerando W/D/L. Si hay empate en puntos, ambas posiciones
    siguen siendo posibles porque el desempate depende de marcadores aún desconocidos.
    """
    d = _detalles_posicion_por_puntos(tabla, equipo, partidos_j3)
    return CotasPosicion(
        int(d["mejor_posicion"].min()),
        int(d["peor_posicion"].max()),
        bool(d["top2_seguro_en_escenario"].all()),
        bool(d["top2_imposible_en_escenario"].all()),
        bool(d["top3_seguro_en_escenario"].all()),
        bool(d["top3_imposible_en_escenario"].all()),
        bool((d["peor_posicion"] == 1).all()),
    )

def _puntos_si_posicion(tabla: pd.DataFrame, equipo: str, partidos_j3: list[dict], posicion: int) -> list[int]:
    pts = []
    for final in _escenarios_puntos_j3(tabla, partidos_j3):
        pi = final[equipo]
        otros = [v for e, v in final.items() if e != equipo]
        mejor = 1 + sum(v > pi for v in otros)
        peor = 1 + sum(v >= pi for v in otros)
        if mejor <= posicion <= peor:
            pts.append(int(pi))
    return pts


def _mapa_oponentes(resultado: dict) -> dict[str, str]:
    partidos = resultado["partidos_por_jornada"][3]
    if len(partidos) != 2:
        raise ValueError("J3 debe contener dos partidos.")
    out = {}
    for p in partidos:
        a, b = str(p["equipo_a"]).strip(), str(p["equipo_b"]).strip()
        out[a], out[b] = b, a
    return out



def win_expectancy_efectiva(
    equipo: str,
    rival: str,
    master: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> float:
    """W_ij del modelo del Mundial 2026, idéntico ajuste al de N01."""
    ei, ej = elos_efectivos(equipo, rival, obtener_elo(equipo, master),
                          obtener_elo(rival, master), host_advantage_elo)
    return float(elo_expected_score(ei, ej))





def clasificar_equipo_pre_j3_64(tabla: pd.DataFrame, equipo: str, partidos_j3: list[dict]) -> dict:
    c = cotas_posicion_por_puntos(tabla, equipo, partidos_j3)
    diag_tie = diagnosticar_ambiguedad_desempate(tabla, equipo, partidos_j3)
    fuentes = diagnosticar_fuentes_competitividad_64(tabla, equipo, partidos_j3)
    pts = int(tabla.loc[tabla["equipo"] == equipo, "PTS"].iloc[0])
    if c.top2_asegurado:
        estado, motivo = "clasificado", "top2_asegurado"
    elif c.top2_imposible:
        estado, motivo = "eliminado", "top2_imposible"
    else:
        estado, motivo = "competitivo", "resultado_j3_puede_afectar_clasificacion"

    if estado != "competitivo":
        fuentes = {
            **fuentes,
            "competitividad_robusta_por_j3": False,
            "competitivo_solo_por_desempates": False,
            "depende_resultado_propio": False,
            "depende_otro_partido_grupo": False,
            "depende_ambos_partidos_intragrupo": False,
            "depende_resultado_propio_robusto": False,
            "depende_otro_partido_grupo_robusto": False,
            "depende_ambos_partidos_intragrupo_robusto": False,
            "sensibilidad_resultado_propio": False,
            "sensibilidad_otro_partido_grupo": False,
            "categoria_diagnostica_competitividad": "stakeless",
        }

    return {
        "estado": estado, "stakeless_equipo": estado != "competitivo", "motivo": motivo,
        "PTS_pre_j3": pts, "mejor_posicion_por_puntos": c.mejor_posicion,
        "peor_posicion_por_puntos": c.peor_posicion,
        "posicion_en_juego": c.mejor_posicion != c.peor_posicion,
        "posicion_potencial_en_juego_por_puntos": c.mejor_posicion != c.peor_posicion,
        "primer_puesto_asegurado": c.primer_puesto_asegurado,
        "top2_asegurado": c.top2_asegurado, "top2_imposible": c.top2_imposible,
        **diag_tie,
        **fuentes,
        "competitivo_con_ambiguedad_desempate": bool(
            estado == "competitivo" and fuentes["sensibilidad_desempate_en_algun_escenario"]
        ),
    }


def clasificar_equipo_pre_j3_48(tabla: pd.DataFrame, equipo: str, partidos_j3: list[dict], contexto: dict) -> dict:
    """
    Estado en 48 usando sólo terceros ya conocidos. La vía de mejores terceros es
    conservadora por puntos: no se inventan diferencias de gol futuras.
    """
    c = cotas_posicion_por_puntos(tabla, equipo, partidos_j3)
    diag_tie = diagnosticar_ambiguedad_desempate(tabla, equipo, partidos_j3)
    fuentes = diagnosticar_fuentes_competitividad_48(tabla, equipo, partidos_j3, contexto)
    pts = int(tabla.loc[tabla["equipo"] == equipo, "PTS"].iloc[0])
    pts3 = _puntos_si_posicion(tabla, equipo, partidos_j3, 3)
    n_prev = int(contexto["cantidad_grupos_finalizados_antes"])
    terceros = contexto["terceros_conocidos_antes"]
    pts_prev = [] if terceros is None or len(terceros) == 0 else [int(x) for x in terceros["PTS"]]
    if len(pts_prev) != n_prev:
        raise ValueError("Terceros conocidos inconsistente con la cronología.")
    futuros = 12 - n_prev - 1
    min3 = min(pts3) if pts3 else pts
    max3 = max(pts3) if pts3 else pts + 3

    tercero_garantizado = c.top3_asegurado and (sum(x >= min3 for x in pts_prev) + futuros <= 7)
    tercero_imposible = (not pts3) or (sum(x > max3 for x in pts_prev) >= 8)

    if c.top2_asegurado:
        estado, motivo = "clasificado", "top2_asegurado"
    elif tercero_garantizado:
        estado, motivo = "clasificado", "mejor_tercero_garantizado_con_info_disponible"
    elif c.top3_imposible:
        estado, motivo = "eliminado", "top3_imposible"
    elif c.top2_imposible and tercero_imposible:
        estado, motivo = "eliminado", "top2_y_mejor_tercero_imposibles"
    else:
        estado, motivo = "competitivo", "j3_o_resultados_externos_pueden_afectar_clasificacion"

    empate_con_tercero_conocido = bool(pts3 and any(x in set(pts3) for x in pts_prev))
    via_tercero_incierta = bool(
        estado == "competitivo" and not c.top2_asegurado and not c.top3_imposible
        and not tercero_garantizado and not tercero_imposible
    )

    if estado != "competitivo":
        fuentes = {
            **fuentes,
            "competitividad_robusta_por_j3": False,
            "dependencia_intergrupal_en_algun_escenario": False,
            "sensibilidad_desempate_en_algun_escenario": False,
            "competitivo_solo_por_desempates": False,
            "depende_resultado_propio": False,
            "depende_otro_partido_grupo": False,
            "depende_ambos_partidos_intragrupo": False,
            "depende_resultado_propio_robusto": False,
            "depende_otro_partido_grupo_robusto": False,
            "depende_ambos_partidos_intragrupo_robusto": False,
            "sensibilidad_resultado_propio": False,
            "sensibilidad_otro_partido_grupo": False,
            "categoria_diagnostica_competitividad": "stakeless",
        }

    return {
        "estado": estado, "stakeless_equipo": estado != "competitivo", "motivo": motivo,
        "PTS_pre_j3": pts, "mejor_posicion_por_puntos": c.mejor_posicion,
        "peor_posicion_por_puntos": c.peor_posicion,
        "posicion_en_juego": c.mejor_posicion != c.peor_posicion,
        "posicion_potencial_en_juego_por_puntos": c.mejor_posicion != c.peor_posicion,
        "primer_puesto_asegurado": c.primer_puesto_asegurado,
        "top2_asegurado": c.top2_asegurado, "top2_imposible": c.top2_imposible,
        "top3_asegurado": c.top3_asegurado, "top3_imposible": c.top3_imposible,
        "grupos_finalizados_antes": n_prev, "terceros_conocidos": len(pts_prev),
        "tercero_asegura_clasificacion": bool(tercero_garantizado),
        "tercero_no_puede_clasificar": bool(tercero_imposible),
        "tercero_puede_empatar_puntos_con_conocido": empate_con_tercero_conocido,
        "via_mejor_tercero_incierta": via_tercero_incierta,
        **diag_tie,
        **fuentes,
        "competitivo_con_ambiguedad_desempate": bool(
            estado == "competitivo" and fuentes["sensibilidad_desempate_en_algun_escenario"]
        ),
    }

def _partidos_desde_equipos(equipos: pd.DataFrame) -> pd.DataFrame:
    filas, vistos = [], set()
    for r in equipos.itertuples(index=False):
        par = tuple(sorted((str(r.equipo), str(r.rival))))
        key = (str(r.group), *par)
        if key in vistos:
            continue
        vistos.add(key)
        sub = equipos[(equipos["group"] == r.group) & equipos["equipo"].isin(par)]
        n = int(sub["stakeless_equipo"].sum())
        estados = sub.set_index("equipo")["estado"].to_dict()
        filas.append({
            "formato": int(r.formato), "escenario": str(r.escenario), "group": str(r.group),
            "equipo_a": par[0], "equipo_b": par[1], "estado_a": estados[par[0]], "estado_b": estados[par[1]],
            "n_equipos_stakeless": n, "stakeless_partido": n >= 1,
            "tipo_stakeless": "competitivo" if n == 0 else ("debil" if n == 1 else "fuerte"),
        })
    return pd.DataFrame(filas)






def resumir_torneo_incentivos(equipos: pd.DataFrame, partidos: pd.DataFrame) -> dict:
    n_total = len(equipos)
    n_comp = int((equipos["estado"] == "competitivo").sum())
    n_clas = int((equipos["estado"] == "clasificado").sum())
    n_elim = int((equipos["estado"] == "eliminado").sum())
    n_stake = int(equipos["stakeless_equipo"].sum())
    n_clas_pos = int(((equipos["estado"] == "clasificado") & equipos["posicion_en_juego"]).sum())

    categorias = equipos.get(
        "categoria_diagnostica_competitividad",
        pd.Series("sin_diagnostico", index=equipos.index),
    )
    n_robusto = int((categorias == "competitivo_robusto_por_j3").sum())
    n_ext = int((categorias == "competitivo_con_dependencia_intergrupal").sum())
    n_solo_tie = int((categorias == "competitivo_solo_por_desempates").sum())
    n_tie_amplio = int(equipos.get(
        "sensibilidad_desempate_en_algun_escenario",
        pd.Series(False, index=equipos.index),
    ).sum())
    n_ext_amplio = int(equipos.get(
        "dependencia_intergrupal_en_algun_escenario",
        pd.Series(False, index=equipos.index),
    ).sum())

    dep_propio = equipos.get("depende_resultado_propio", pd.Series(False, index=equipos.index))
    dep_otro = equipos.get("depende_otro_partido_grupo", pd.Series(False, index=equipos.index))
    dep_ambos = equipos.get("depende_ambos_partidos_intragrupo", pd.Series(False, index=equipos.index))
    dep_propio_r = equipos.get("depende_resultado_propio_robusto", pd.Series(False, index=equipos.index))
    dep_otro_r = equipos.get("depende_otro_partido_grupo_robusto", pd.Series(False, index=equipos.index))
    dep_ambos_r = equipos.get("depende_ambos_partidos_intragrupo_robusto", pd.Series(False, index=equipos.index))

    suma_w = float(equipos["stakeless_ponderado_equipo"].sum())
    media_w_stake = (
        float(equipos.loc[equipos["stakeless_equipo"], "W_vs_rival"].mean())
        if n_stake else 0.0
    )
    return {
        "formato": int(equipos["formato"].iloc[0]), "escenario": str(equipos["escenario"].iloc[0]),
        "n_equipos_j3": n_total, "n_partidos_j3": len(partidos),
        "n_equipos_competitivos": n_comp,
        "n_equipos_stakeless": n_stake,
        "n_equipos_ya_clasificados": n_clas,
        "n_equipos_ya_eliminados": n_elim,
        "tasa_equipos_stakeless": float(equipos["stakeless_equipo"].mean()),
        "tasa_equipos_ya_clasificados": float((equipos["estado"] == "clasificado").mean()),
        "tasa_equipos_ya_eliminados": float((equipos["estado"] == "eliminado").mean()),
        "weighted_stakeless_equipo": float(equipos["stakeless_ponderado_equipo"].mean()),
        "suma_weighted_stakeless_equipo": suma_w,
        "media_W_entre_equipos_stakeless": media_w_stake,
        "n_partidos_competitivos": int((partidos["tipo_stakeless"] == "competitivo").sum()),
        "n_partidos_debilmente_stakeless": int((partidos["tipo_stakeless"] == "debil").sum()),
        "n_partidos_fuertemente_stakeless": int((partidos["tipo_stakeless"] == "fuerte").sum()),
        "tasa_partidos_stakeless": float(partidos["stakeless_partido"].mean()),
        "tasa_partidos_debilmente_stakeless": float((partidos["tipo_stakeless"] == "debil").mean()),
        "tasa_partidos_fuertemente_stakeless": float((partidos["tipo_stakeless"] == "fuerte").mean()),
        "tasa_clasificados_con_posicion_en_juego": float(n_clas_pos / n_total),
        "tasa_clasificados_con_posicion_en_juego_sobre_total": float(n_clas_pos / n_total),
        "tasa_clasificados_con_posicion_en_juego_condicional": float(n_clas_pos / n_clas) if n_clas else 0.0,

        "n_competitivos_robustos_por_j3": n_robusto,
        "n_competitivos_dependencia_intergrupal_no_robusta": n_ext,
        "n_competitivos_solo_desempates": n_solo_tie,
        "n_competitivos_sensibles_desempate_en_algun_escenario": n_tie_amplio,
        "n_competitivos_con_dependencia_intergrupal_en_algun_escenario": n_ext_amplio,
        "tasa_competitivos_robustos_sobre_competitivos": float(n_robusto / n_comp) if n_comp else 0.0,
        "tasa_competitivos_dependencia_intergrupal_no_robusta_sobre_competitivos": float(n_ext / n_comp) if n_comp else 0.0,
        "tasa_competitivos_solo_desempates_sobre_competitivos": float(n_solo_tie / n_comp) if n_comp else 0.0,

        # Dependencias intragrupales generales: pueden incluir una transición hacia/desde incertidumbre.
        "n_competitivos_dependen_resultado_propio": int(dep_propio.sum()),
        "n_competitivos_dependen_otro_partido_grupo": int(dep_otro.sum()),
        "n_competitivos_dependen_ambos_partidos_intragrupo": int(dep_ambos.sum()),
        "tasa_competitivos_dependen_resultado_propio": float(dep_propio.sum() / n_comp) if n_comp else 0.0,
        "tasa_competitivos_dependen_otro_partido_grupo": float(dep_otro.sum() / n_comp) if n_comp else 0.0,
        "tasa_competitivos_dependen_ambos_partidos_intragrupo": float(dep_ambos.sum() / n_comp) if n_comp else 0.0,

        # Subconjunto robusto Q-seguro frente a E-seguro.
        "n_competitivos_dependen_resultado_propio_robusto": int(dep_propio_r.sum()),
        "n_competitivos_dependen_otro_partido_grupo_robusto": int(dep_otro_r.sum()),
        "n_competitivos_dependen_ambos_partidos_intragrupo_robusto": int(dep_ambos_r.sum()),
        "n_competitivos_sensibles_resultado_propio": int(dep_propio.sum()),
        "n_competitivos_sensibles_otro_partido_grupo": int(dep_otro.sum()),
        "tasa_competitivos_dependen_resultado_propio_robusto": float(dep_propio_r.sum() / n_comp) if n_comp else 0.0,
        "tasa_competitivos_dependen_otro_partido_grupo_robusto": float(dep_otro_r.sum() / n_comp) if n_comp else 0.0,
        "tasa_competitivos_dependen_ambos_partidos_intragrupo_robusto": float(dep_ambos_r.sum() / n_comp) if n_comp else 0.0,

        "n_competitivos_con_ambiguedad_desempate": n_tie_amplio,
        "tasa_competitivos_con_ambiguedad_desempate_sobre_total": float(n_tie_amplio / n_total),
    }

def validar_contextos_jornada3_48(torneo: dict) -> pd.DataFrame:
    """Comprueba que ningún grupo reciba información de grupos todavía no finalizados."""
    if "contextos_jornada3" not in torneo:
        raise KeyError("El torneo 48 debe incluir contextos_jornada3.")
    ctxs = torneo["contextos_jornada3"]
    if set(ctxs) != set(torneo["resultados_grupos"]):
        raise AssertionError("Los contextos J3 no cubren exactamente los 12 grupos.")
    filas = []
    for g, ctx in ctxs.items():
        prev = tuple(ctx["grupos_finalizados_antes"])
        n_prev = int(ctx["cantidad_grupos_finalizados_antes"])
        terceros = ctx["terceros_conocidos_antes"]
        if len(prev) != n_prev or len(terceros) != n_prev:
            raise AssertionError(f"Grupo {g}: cronología inconsistente.")
        grupos_terceros = set(terceros["group"].astype(str)) if len(terceros) else set()
        if grupos_terceros != set(map(str, prev)):
            raise AssertionError(f"Grupo {g}: aparecen terceros de grupos no disponibles.")
        if str(g) in set(map(str, prev)):
            raise AssertionError(f"Grupo {g}: el propio grupo aparece como finalizado antes de jugar.")
        filas.append({
            "group": str(g), "bloque_cierre": int(ctx["bloque_cierre"]),
            "cantidad_grupos_finalizados_antes": n_prev,
            "grupos_finalizados_antes": ",".join(map(str, prev)),
            "terceros_conocidos": len(terceros),
        })
    diag = pd.DataFrame(filas).sort_values(["bloque_cierre", "group"]).reset_index(drop=True)
    if len(diag) == 12 and diag["bloque_cierre"].nunique() == 12:
        if diag["cantidad_grupos_finalizados_antes"].tolist() != list(range(12)):
            raise AssertionError("La cronología 2026 no progresa de 0 a 11 grupos conocidos.")
    return diag





def validar_invariantes_incentivos(analisis: dict, n_equipos: int, n_partidos: int) -> None:
    """Chequeos estructurales y algebraicos que deben valer en cualquier torneo."""
    eq, pa = analisis["equipos_j3"], analisis["partidos_j3"]
    assert len(eq) == n_equipos and eq["equipo"].nunique() == n_equipos
    assert len(pa) == n_partidos
    assert set(eq["estado"]).issubset({"clasificado", "eliminado", "competitivo"})
    assert pa["n_equipos_stakeless"].isin([0, 1, 2]).all()
    assert (eq["stakeless_equipo"] == (eq["estado"] != "competitivo")).all()
    assert int(eq["stakeless_equipo"].sum()) == int(
        (eq["estado"] == "clasificado").sum() + (eq["estado"] == "eliminado").sum()
    )
    assert eq["W_vs_rival"].between(0, 1, inclusive="neither").all()
    assert eq["stakeless_ponderado_equipo"].between(0, 1, inclusive="both").all()
    assert (eq.loc[~eq["stakeless_equipo"], "stakeless_ponderado_equipo"] == 0).all()
    assert int(
        (pa["tipo_stakeless"] == "competitivo").sum()
        + (pa["tipo_stakeless"] == "debil").sum()
        + (pa["tipo_stakeless"] == "fuerte").sum()
    ) == n_partidos
    assert (pa["stakeless_partido"] == (pa["tipo_stakeless"] != "competitivo")).all()
    assert int((pa["tipo_stakeless"] != "competitivo").sum()) == int(
        (pa["tipo_stakeless"] == "debil").sum() + (pa["tipo_stakeless"] == "fuerte").sum()
    )

    if "categoria_diagnostica_competitividad" in eq.columns:
        assert (eq.loc[eq["estado"] != "competitivo", "categoria_diagnostica_competitividad"] == "stakeless").all()
        cats_comp = set(eq.loc[eq["estado"] == "competitivo", "categoria_diagnostica_competitividad"])
        permitidas = {
            "competitivo_robusto_por_j3",
            "competitivo_con_dependencia_intergrupal",
            "competitivo_solo_por_desempates",
            "competitivo_sensible_a_desempates",
            "competitivo_incierto_conservador",
            "sin_incertidumbre_diagnostica",
        }
        assert cats_comp.issubset(permitidas)

    flags_intra = [
        "depende_resultado_propio",
        "depende_otro_partido_grupo",
        "depende_ambos_partidos_intragrupo",
        "depende_resultado_propio_robusto",
        "depende_otro_partido_grupo_robusto",
        "depende_ambos_partidos_intragrupo_robusto",
        "sensibilidad_resultado_propio",
        "sensibilidad_otro_partido_grupo",
    ]
    if set(flags_intra).issubset(eq.columns):
        st = eq["estado"] != "competitivo"
        assert not eq.loc[st, flags_intra].any(axis=None)
        assert (
            eq["depende_ambos_partidos_intragrupo"]
            == (eq["depende_resultado_propio"] & eq["depende_otro_partido_grupo"])
        ).all()
        assert (
            eq["depende_ambos_partidos_intragrupo_robusto"]
            == (
                eq["depende_resultado_propio_robusto"]
                & eq["depende_otro_partido_grupo_robusto"]
            )
        ).all()
        assert (eq["depende_resultado_propio"] == eq["sensibilidad_resultado_propio"]).all()
        assert (eq["depende_otro_partido_grupo"] == eq["sensibilidad_otro_partido_grupo"]).all()
        assert (~eq["depende_resultado_propio_robusto"] | eq["depende_resultado_propio"]).all()
        assert (~eq["depende_otro_partido_grupo_robusto"] | eq["depende_otro_partido_grupo"]).all()

def analizar_torneo_incentivos_64(
    torneo: dict,
    master: pd.DataFrame,
    escenario: str = "64",
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    filas = []
    for g, res in torneo["resultados_grupos"].items():
        tabla, partidos = res["snapshots"]["tabla_pre_jornada_3"], res["partidos_por_jornada"][3]
        rivales = _mapa_oponentes(res)
        for eq in tabla["equipo"].astype(str):
            info = clasificar_equipo_pre_j3_64(tabla, eq, partidos)
            w = win_expectancy_efectiva(
                eq, rivales[eq], master, host_advantage_elo=host_advantage_elo
            )
            filas.append({"formato":64,"escenario":escenario,"group":str(g),"equipo":eq,"rival":rivales[eq],
                          **info,"W_vs_rival":w,"stakeless_ponderado_equipo":w if info["stakeless_equipo"] else 0.0})
    equipos = pd.DataFrame(filas); partidos = _partidos_desde_equipos(equipos)
    salida = {"equipos_j3":equipos,"partidos_j3":partidos,"resumen":resumir_torneo_incentivos(equipos,partidos)}
    validar_invariantes_incentivos(salida, 64, 32)
    return salida


def analizar_torneo_incentivos_48(
    torneo: dict,
    master: pd.DataFrame,
    escenario: str = "48_real",
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    if "contextos_jornada3" not in torneo:
        raise KeyError("El torneo 48 debe incluir contextos_jornada3.")
    validar_contextos_jornada3_48(torneo)
    filas = []
    for g, res in torneo["resultados_grupos"].items():
        tabla, partidos = res["snapshots"]["tabla_pre_jornada_3"], res["partidos_por_jornada"][3]
        rivales, ctx = _mapa_oponentes(res), torneo["contextos_jornada3"][g]
        for eq in tabla["equipo"].astype(str):
            info = clasificar_equipo_pre_j3_48(tabla, eq, partidos, ctx)
            w = win_expectancy_efectiva(
                eq, rivales[eq], master, host_advantage_elo=host_advantage_elo
            )
            filas.append({"formato":48,"escenario":escenario,"group":str(g),"equipo":eq,"rival":rivales[eq],
                          "bloque_cierre":int(ctx["bloque_cierre"]),**info,
                          "W_vs_rival":w,"stakeless_ponderado_equipo":w if info["stakeless_equipo"] else 0.0})
    equipos = pd.DataFrame(filas); partidos = _partidos_desde_equipos(equipos)
    salida = {"equipos_j3":equipos,"partidos_j3":partidos,"resumen":resumir_torneo_incentivos(equipos,partidos)}
    validar_invariantes_incentivos(salida, 48, 24)
    return salida

def ejecutar_monte_carlo_48(
    grupos,
    bloques_cierre,
    master,
    n_simulaciones: int,
    seed: int,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> pd.DataFrame:
    root, filas = np.random.default_rng(seed), []
    for rep in range(1, n_simulaciones + 1):
        st = int(root.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32))
        torneo = simular_formato_48(
            grupos,
            np.random.default_rng(st),
            master,
            bloques_cierre=bloques_cierre,
            host_advantage_elo=host_advantage_elo,
        )
        filas.append({
            "rep": rep,
            "seed_torneo": st,
            "host_advantage_elo": float(host_advantage_elo),
            **analizar_torneo_incentivos_48(
                torneo,
                master,
                host_advantage_elo=host_advantage_elo,
            )["resumen"],
        })
    return pd.DataFrame(filas)



def ejecutar_monte_carlo_48_por_sorteo(
    bombos,
    bloques_cierre,
    master,
    n_sorteos: int,
    n_torneos_por_sorteo: int,
    seed_sorteos: int,
    seed_partidos: int,
    escenario: str = "48_redraw",
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> pd.DataFrame:
    """Monte Carlo estructural del formato 48 con dos fuentes de variación.

    Primero genera sorteos con objetivo uniforme sobre las asignaciones válidas
    de los mismos 48 participantes y luego simula varios torneos dentro de cada
    sorteo. La cronología de J3 queda asociada a las etiquetas A-L del calendario
    2026. Se conserva metadata del sampler para auditar aceptación y pasos MCMC.
    """
    sorteos = generar_sorteos_48(
        bombos,
        n_sorteos=n_sorteos,
        seed=seed_sorteos,
    )
    root, filas = np.random.default_rng(seed_partidos), []
    for s in sorteos:
        for rep in range(1, n_torneos_por_sorteo + 1):
            st = int(root.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32))
            torneo = simular_formato_48(
                s["grupos"],
                np.random.default_rng(st),
                master,
                bloques_cierre=bloques_cierre,
                host_advantage_elo=host_advantage_elo,
            )
            resumen = analizar_torneo_incentivos_48(
                torneo,
                master,
                escenario=escenario,
                host_advantage_elo=host_advantage_elo,
            )["resumen"]
            filas.append({
                "sorteo_id": s["sorteo_id"],
                "seed_sorteo": s["seed_sorteo"],
                "rep": rep,
                "seed_torneo": st,
                "sampler": s.get("sampler"),
                "mcmc_steps": s.get("mcmc_steps"),
                "mcmc_acceptance_rate": s.get("mcmc_acceptance_rate"),
                "host_advantage_elo": float(host_advantage_elo),
                **resumen,
            })
    return pd.DataFrame(filas)


def ejecutar_monte_carlo_64(
    bombos,
    master,
    n_sorteos: int,
    n_torneos_por_sorteo: int,
    seed_sorteos: int,
    seed_partidos: int,
    escenario: str,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> pd.DataFrame:
    sorteos = generar_sorteos_64(bombos, n_sorteos=n_sorteos, seed=seed_sorteos)
    root, filas = np.random.default_rng(seed_partidos), []
    for s in sorteos:
        for rep in range(1, n_torneos_por_sorteo + 1):
            st = int(root.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32))
            torneo = simular_formato_64(
                s["grupos"],
                np.random.default_rng(st),
                master,
                host_advantage_elo=host_advantage_elo,
            )
            filas.append({
                "sorteo_id": s["sorteo_id"],
                "seed_sorteo": s["seed_sorteo"],
                "rep": rep,
                "seed_torneo": st,
                "sampler": s.get("sampler"),
                "mcmc_steps": s.get("mcmc_steps"),
                "mcmc_acceptance_rate": s.get("mcmc_acceptance_rate"),
                "host_advantage_elo": float(host_advantage_elo),
                **analizar_torneo_incentivos_64(
                    torneo,
                    master,
                    escenario,
                    host_advantage_elo=host_advantage_elo,
                )["resumen"],
            })
    return pd.DataFrame(filas)



_METRICAS_MC_DEFAULT = [
    "tasa_equipos_stakeless",
    "tasa_equipos_ya_clasificados",
    "tasa_equipos_ya_eliminados",
    "weighted_stakeless_equipo",
    "suma_weighted_stakeless_equipo",
    "tasa_partidos_stakeless",
    "tasa_partidos_debilmente_stakeless",
    "tasa_partidos_fuertemente_stakeless",
    "tasa_clasificados_con_posicion_en_juego_sobre_total",
    "tasa_clasificados_con_posicion_en_juego_condicional",
]



def resumir_monte_carlo(corridas: pd.DataFrame, metricas: Iterable[str] | None = None) -> pd.DataFrame:
    """Media, SE e IC95 suponiendo corridas independientes.

    Para diseños con varios torneos por sorteo usar resumir_monte_carlo_por_sorteo.
    """
    if metricas is None:
        metricas = _METRICAS_MC_DEFAULT
    n, filas = len(corridas), []
    for m in metricas:
        x = pd.to_numeric(corridas[m], errors="raise")
        media = float(x.mean()); se = float(x.std(ddof=1)/math.sqrt(n)) if n > 1 else float("nan")
        filas.append({"metrica":m,"n_corridas":n,"estimacion":media,"error_estandar":se,
                      "ic95_inf":media-student_t.ppf(.975, n-1)*se if n>1 else float("nan"),
                      "ic95_sup":media+student_t.ppf(.975, n-1)*se if n>1 else float("nan"),
                      "unidad_independiente":"torneo"})
    return pd.DataFrame(filas)


def resumir_monte_carlo_por_sorteo(
    corridas: pd.DataFrame, metricas: Iterable[str] | None = None
) -> pd.DataFrame:
    """Resumen jerárquico usando el sorteo como unidad independiente.

    Primero promedia los torneos que comparten un mismo sorteo y luego calcula
    SE/IC95 entre sorteos. Se usa tanto para el redraw estructural de 48 como
    para los escenarios contrafactuales de 64.
    """
    if "sorteo_id" not in corridas.columns:
        raise KeyError("Las corridas deben contener sorteo_id.")
    if metricas is None:
        metricas = _METRICAS_MC_DEFAULT
    metricas = list(metricas)
    faltantes = [m for m in metricas if m not in corridas.columns]
    if faltantes:
        raise KeyError(f"Faltan métricas en corridas: {faltantes}")

    por_sorteo = corridas.groupby("sorteo_id", sort=True)[metricas].mean(numeric_only=True)
    n, filas = len(por_sorteo), []
    for m in metricas:
        x = pd.to_numeric(por_sorteo[m], errors="raise")
        media = float(x.mean())
        se = float(x.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan")
        filas.append({
            "metrica": m,
            "n_sorteos": n,
            "n_corridas_totales": len(corridas),
            "estimacion": media,
            "error_estandar": se,
            "ic95_inf": media - student_t.ppf(.975, n-1) * se if n > 1 else float("nan"),
            "ic95_sup": media + student_t.ppf(.975, n-1) * se if n > 1 else float("nan"),
            "unidad_independiente": "sorteo",
        })
    return pd.DataFrame(filas)


def resumir_monte_carlo_64_por_sorteo(
    corridas: pd.DataFrame, metricas: Iterable[str] | None = None
) -> pd.DataFrame:
    """Alias retrocompatible del resumen genérico por sorteo."""
    return resumir_monte_carlo_por_sorteo(corridas, metricas=metricas)


