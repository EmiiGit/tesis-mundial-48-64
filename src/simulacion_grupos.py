"""
src/simulacion_grupos.py
------------------------
Módulo reutilizable del simulador de la fase de grupos para la tesis
"Mundial 48 vs 64 equipos".

Extrae la lógica de simulación, fixture, snapshots temporales y la aproximación
de desempates documentada en Notebook 02 a partir del Art. 13 FIFA 2026.

Se implementan H2H, DG/GF generales y Ranking FIFA. La conducta disciplinaria
(fair play) no se simula, por lo que NO se afirma equivalencia exacta con el
desempate oficial completo.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from src.modelo_partido import simular_partido, DEFAULT_HOST_ADVANTAGE_ELO


def crear_tabla_grupo(equipos: list[str]) -> pd.DataFrame:
    """
    Inicializa la tabla de posiciones básica para un grupo de 4 equipos.
    """
    if not isinstance(equipos, (list, tuple)):
        raise TypeError("El argumento 'equipos' debe ser una lista o tupla de strings.")
    
    if len(equipos) != 4:
        raise ValueError(f"Se requieren exactamente 4 equipos para el grupo. Se recibieron {len(equipos)}.")
    
    equipos_limpios = [str(eq).strip() for eq in equipos]
    if any(len(eq) == 0 for eq in equipos_limpios):
        raise ValueError("Los nombres de los equipos no pueden estar vacíos.")
    
    if len(set(equipos_limpios)) != 4:
        raise ValueError(f"Existen nombres de equipos duplicados en la lista: {equipos_limpios}.")
    
    columnas_stats = ['PJ', 'PG', 'PE', 'PP', 'GF', 'GC', 'DG', 'PTS']
    df_tabla = pd.DataFrame(0, index=equipos_limpios, columns=columnas_stats, dtype=int)
    df_tabla.index.name = 'equipo'
    
    return df_tabla.reset_index()


def actualizar_tabla_con_partido(
    tabla: pd.DataFrame,
    equipo_a: str,
    equipo_b: str,
    goles_a: int,
    goles_b: int
) -> pd.DataFrame:
    """
    Actualiza las estadísticas de la tabla de posiciones tras procesar el resultado de un partido.
    """
    if not isinstance(goles_a, (int, np.integer)) or not isinstance(goles_b, (int, np.integer)):
        raise TypeError(f"Los goles deben ser enteros. Se recibió: goles_a={type(goles_a)}, goles_b={type(goles_b)}.")
    
    if goles_a < 0 or goles_b < 0:
        raise ValueError(f"Los goles no pueden ser negativos. Se recibió: {goles_a} y {goles_b}.")
    
    eq_a = str(equipo_a).strip()
    eq_b = str(equipo_b).strip()
    
    if eq_a == eq_b:
        raise ValueError(f"Un equipo no puede jugar contra sí mismo ('{eq_a}').")
    
    if "equipo" not in tabla.columns:
        raise KeyError("La tabla debe contener la columna 'equipo'.")
    
    equipos_en_tabla = set(tabla["equipo"])
    if eq_a not in equipos_en_tabla:
        raise ValueError(f"El equipo '{eq_a}' no existe en la tabla del grupo.")
    if eq_b not in equipos_en_tabla:
        raise ValueError(f"El equipo '{eq_b}' no existe en la tabla del grupo.")
    
    df_res = tabla.copy()
    df_res = df_res.set_index("equipo", drop=False)
    
    g_a = int(goles_a)
    g_b = int(goles_b)
    
    # Partidos Jugados
    df_res.loc[eq_a, "PJ"] += 1
    df_res.loc[eq_b, "PJ"] += 1
    
    # Goles a Favor y Goles en Contra
    df_res.loc[eq_a, "GF"] += g_a
    df_res.loc[eq_a, "GC"] += g_b
    
    df_res.loc[eq_b, "GF"] += g_b
    df_res.loc[eq_b, "GC"] += g_a
    
    # Puntuación y resultados
    if g_a > g_b:
        df_res.loc[eq_a, "PG"] += 1
        df_res.loc[eq_a, "PTS"] += 3
        df_res.loc[eq_b, "PP"] += 1
    elif g_a < g_b:
        df_res.loc[eq_b, "PG"] += 1
        df_res.loc[eq_b, "PTS"] += 3
        df_res.loc[eq_a, "PP"] += 1
    else:
        df_res.loc[eq_a, "PE"] += 1
        df_res.loc[eq_a, "PTS"] += 1
        df_res.loc[eq_b, "PE"] += 1
        df_res.loc[eq_b, "PTS"] += 1
    
    # Recalcular Diferencia de Gol
    df_res.loc[eq_a, "DG"] = df_res.loc[eq_a, "GF"] - df_res.loc[eq_a, "GC"]
    df_res.loc[eq_b, "DG"] = df_res.loc[eq_b, "GF"] - df_res.loc[eq_b, "GC"]
    
    return df_res.reset_index(drop=True)


def construir_fixture_grupo(equipos: list[str]) -> list[dict]:
    """
    Construye el fixture de 6 partidos para un grupo de 4 equipos,
    organizados en 3 jornadas de 2 partidos cada una.

    Precondición:
    -------------
    'equipos' debe ser una lista con exactamente 4 selecciones ordenadas según
    su slot en el grupo (slot_in_group 1, 2, 3 y 4).
    """
    if len(equipos) != 4:
        raise ValueError(f"Se requieren exactamente 4 equipos. Se recibieron {len(equipos)}.")
    
    eqs = [str(eq).strip() for eq in equipos]
    if len(set(eqs)) != 4:
        raise ValueError("Los nombres de los equipos deben ser únicos.")
    
    fixture = [
        {"jornada": 1, "equipo_a": eqs[0], "equipo_b": eqs[1]},
        {"jornada": 1, "equipo_a": eqs[2], "equipo_b": eqs[3]},
        {"jornada": 2, "equipo_a": eqs[0], "equipo_b": eqs[2]},
        {"jornada": 2, "equipo_a": eqs[1], "equipo_b": eqs[3]},
        {"jornada": 3, "equipo_a": eqs[0], "equipo_b": eqs[3]},
        {"jornada": 3, "equipo_a": eqs[1], "equipo_b": eqs[2]},
    ]
    return fixture


def validar_resultados_fijos(resultados_fijos: list[dict], equipos: list[str]) -> list[dict]:
    """
    Valida la lista de marcadores prefijados para el modo determinista.
    Exige exactamente 6 marcadores entre los 4 equipos del grupo, sin duplicados ni faltantes,
    con goles válidos (enteros >= 0).
    """
    if not isinstance(resultados_fijos, (list, tuple)):
        raise TypeError("El argumento 'resultados_fijos' debe ser una lista de diccionarios.")
    
    if len(resultados_fijos) != 6:
        raise ValueError(f"Se esperaban exactamente 6 marcadores fijos. Se recibieron {len(resultados_fijos)}.")
    
    set_equipos = set(str(eq).strip() for eq in equipos)
    fixture_esperado = set()
    eq_list = list(set_equipos)
    for i in range(len(eq_list)):
        for j in range(i + 1, len(eq_list)):
            fixture_esperado.add(tuple(sorted([eq_list[i], eq_list[j]])))

    pares_recibidos = set()
    marcadores_validados = []
    
    for idx, rf in enumerate(resultados_fijos):
        if not isinstance(rf, dict):
            raise TypeError(f"El elemento {idx} de resultados_fijos no es un diccionario.")
        
        for k in ["equipo_a", "equipo_b", "goles_a", "goles_b"]:
            if k not in rf:
                raise KeyError(f"El marcador {idx} no contiene la clave '{k}'.")
        
        eq_a = str(rf["equipo_a"]).strip()
        eq_b = str(rf["equipo_b"]).strip()
        g_a = rf["goles_a"]
        g_b = rf["goles_b"]
        
        if eq_a not in set_equipos:
            raise ValueError(f"El equipo '{eq_a}' no pertenece al grupo: {set_equipos}.")
        if eq_b not in set_equipos:
            raise ValueError(f"El equipo '{eq_b}' no pertenece al grupo: {set_equipos}.")
        if eq_a == eq_b:
            raise ValueError(f"Un equipo no puede jugar contra sí mismo: '{eq_a}'.")
            
        if not isinstance(g_a, (int, np.integer)) or not isinstance(g_b, (int, np.integer)):
            raise TypeError(f"Los goles deben ser enteros. Recibido: goles_a={type(g_a)}, goles_b={type(g_b)}.")
        
        if g_a < 0 or g_b < 0:
            raise ValueError(f"Los goles no pueden ser negativos. Recibido: {g_a} y {g_b}.")
        
        par = tuple(sorted([eq_a, eq_b]))
        if par in pares_recibidos:
            raise ValueError(f"El enfrentamiento '{eq_a}' vs '{eq_b}' está duplicado en resultados_fijos.")
        pares_recibidos.add(par)
        
        marcadores_validados.append({
            "jornada": rf.get("jornada", None),
            "equipo_a": eq_a,
            "equipo_b": eq_b,
            "goles_a": int(g_a),
            "goles_b": int(g_b),
            "lambda_a": None,
            "lambda_b": None,
            "condicion": "Determinista (Marcador fijo)"
        })

    if pares_recibidos != fixture_esperado:
        faltantes = fixture_esperado - pares_recibidos
        raise ValueError(f"Faltan enfrentamientos en resultados_fijos: {faltantes}")
        
    return marcadores_validados


def obtener_fifa_rank(equipo: str, df_master_teams: pd.DataFrame) -> int:
    """
    Obtiene la posición oficial en el Ranking FIFA al 11/06/2026 para desempate.
    Lanza una excepción explícita si df_master_teams es None, si el equipo no se encuentra o si tiene un ranking nulo.
    """
    if df_master_teams is None:
        raise ValueError(f"Se requiere df_master_teams para obtener el Ranking FIFA de '{equipo}'.")
        
    if "team_name" not in df_master_teams.columns or "fifa_rank_2026-06-11" not in df_master_teams.columns:
        raise KeyError("El DataFrame maestro debe contener las columnas 'team_name' y 'fifa_rank_2026-06-11'.")
    
    filtro = (
        df_master_teams["team_name"].str.strip().str.lower()
        == equipo.strip().lower()
    )
    res = df_master_teams[filtro]
    if len(res) == 0:
        raise ValueError(f"No se encontró el Ranking FIFA para la selección '{equipo}' en df_master_teams.")
    
    val = res.iloc[0]["fifa_rank_2026-06-11"]
    if pd.isna(val):
        raise ValueError(f"El Ranking FIFA para la selección '{equipo}' es nulo/inválido.")
    
    return int(val)


def resolver_desempate_h2h_recursivo(
    subgrupo: list[str],
    partidos_procesados: list[dict],
    tabla_general: pd.DataFrame,
    df_master_teams: pd.DataFrame
) -> list[str]:
    """
    Resuelve el desempate entre un subgrupo de selecciones empatadas en puntos generales (PTS),
    aplicando recursivamente los criterios H2H, luego DG/GF generales y finalmente Ranking FIFA.
    """
    if len(subgrupo) <= 1:
        return list(subgrupo)
    
    # 1. Métricas Head-to-Head entre los miembros del subgrupo
    stats_h2h = {eq: {"h2h_PTS": 0, "h2h_GF": 0, "h2h_GC": 0, "h2h_DG": 0} for eq in subgrupo}
    set_subgroup = set(subgrupo)
    
    for p in partidos_procesados:
        eq_a = p["equipo_a"]
        eq_b = p["equipo_b"]
        g_a = p["goles_a"]
        g_b = p["goles_b"]
        
        if eq_a in set_subgroup and eq_b in set_subgroup:
            stats_h2h[eq_a]["h2h_GF"] += g_a
            stats_h2h[eq_a]["h2h_GC"] += g_b
            stats_h2h[eq_b]["h2h_GF"] += g_b
            stats_h2h[eq_b]["h2h_GC"] += g_a
            
            if g_a > g_b:
                stats_h2h[eq_a]["h2h_PTS"] += 3
            elif g_a < g_b:
                stats_h2h[eq_b]["h2h_PTS"] += 3
            else:
                stats_h2h[eq_a]["h2h_PTS"] += 1
                stats_h2h[eq_b]["h2h_PTS"] += 1

    for eq in subgrupo:
        stats_h2h[eq]["h2h_DG"] = stats_h2h[eq]["h2h_GF"] - stats_h2h[eq]["h2h_GC"]

    grupos_h2h = {}
    for eq in subgrupo:
        tup = (stats_h2h[eq]["h2h_PTS"], stats_h2h[eq]["h2h_DG"], stats_h2h[eq]["h2h_GF"])
        grupos_h2h.setdefault(tup, []).append(eq)

    tuplas_ordenadas = sorted(grupos_h2h.keys(), reverse=True)
    
    # Si H2H dividió el grupo, reaplicar a cualquier subconjunto restante de tamaño > 1
    if len(tuplas_ordenadas) > 1:
        resultado_ordenado = []
        for tup in tuplas_ordenadas:
            sub = grupos_h2h[tup]
            if len(sub) == 1:
                resultado_ordenado.append(sub[0])
            else:
                sub_resuelto = resolver_desempate_h2h_recursivo(sub, partidos_procesados, tabla_general, df_master_teams)
                resultado_ordenado.extend(sub_resuelto)
        return resultado_ordenado

    # Si H2H no desempató, pasar a DG General y GF General de la tabla
    tabla_sub = tabla_general[tabla_general["equipo"].isin(subgrupo)].copy()
    
    grupos_general = {}
    for _, row in tabla_sub.iterrows():
        eq = row["equipo"]
        tup_gen = (row["DG"], row["GF"])
        grupos_general.setdefault(tup_gen, []).append(eq)

    tuplas_gen_ordenadas = sorted(grupos_general.keys(), reverse=True)
    
    resultado_ordenado = []
    for tup_gen in tuplas_gen_ordenadas:
        sub_gen = grupos_general[tup_gen]
        if len(sub_gen) == 1:
            resultado_ordenado.append(sub_gen[0])
        else:
            # Fallback final: Ranking FIFA (menor número = mejor posición)
            sub_fifa = sorted(sub_gen, key=lambda eq: obtener_fifa_rank(eq, df_master_teams))
            resultado_ordenado.extend(sub_fifa)
            
    return resultado_ordenado


def ordenar_tabla_grupo_completa(
    tabla: pd.DataFrame,
    partidos_procesados: list[dict],
    df_master_teams: pd.DataFrame = None
) -> pd.DataFrame:
    """
    Ordena la tabla siguiendo los criterios deportivos del Art. 13 hasta GF.

    La conducta disciplinaria no se modela; si el empate persiste se usa
    directamente el Ranking FIFA más reciente como fallback determinista.
    Por ello esta función es una aproximación explícita al desempate oficial.
    """
    df_res = tabla.copy()
    
    grupos_pts = {}
    for _, row in df_res.iterrows():
        pts = row["PTS"]
        grupos_pts.setdefault(pts, []).append(row["equipo"])
        
    pts_ordenados = sorted(grupos_pts.keys(), reverse=True)
    
    orden_final_equipos = []
    for pts in pts_ordenados:
        subgrupo = grupos_pts[pts]
        if len(subgrupo) == 1:
            orden_final_equipos.append(subgrupo[0])
        else:
            sub_resuelto = resolver_desempate_h2h_recursivo(subgrupo, partidos_procesados, df_res, df_master_teams)
            orden_final_equipos.extend(sub_resuelto)
            
    df_res = df_res.set_index("equipo").loc[orden_final_equipos].reset_index()
    df_res.index = range(1, len(df_res) + 1)
    df_res.index.name = "posicion"
    
    cols_presentacion = ["equipo", "PJ", "PG", "PE", "PP", "GF", "GC", "DG", "PTS"]
    return df_res.reset_index()[["posicion"] + cols_presentacion]


def simular_grupo(
    equipos: list[str],
    rng: np.random.Generator = None,
    df_master_teams: pd.DataFrame = None,
    resultados_fijos: list[dict] = None,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """
    Simula completamente la fase de grupos para 4 selecciones.
    """
    if len(equipos) != 4:
        raise ValueError(f"Se requieren exactamente 4 equipos. Se recibieron {len(equipos)}.")
    
    eqs = [str(eq).strip() for eq in equipos]
    if len(set(eqs)) != 4:
        raise ValueError(f"Equipos duplicados en la lista: {eqs}.")
    
    if resultados_fijos is None and rng is None:
        raise ValueError("Debe proporcionar un generador RNG para modo probabilístico o resultados_fijos para determinista.")

    if resultados_fijos is None and df_master_teams is None:
        raise ValueError("Debe proporcionar df_master_teams para la simulación probabilística de partidos.")

    tabla_actual = crear_tabla_grupo(eqs)
    fixture = construir_fixture_grupo(eqs)
    
    snapshots = {
        "tabla_inicial": tabla_actual.copy(),
        "tabla_pre_jornada_1": tabla_actual.copy()
    }
    
    partidos_simulados = []
    partidos_por_jornada = {1: [], 2: [], 3: []}
    
    # En modo determinista, validamos marcadores y desacoplamos del modelo de goles
    if resultados_fijos is not None:
        fijos_validados = validar_resultados_fijos(resultados_fijos, eqs)
        dict_fijos = {}
        for rf in fijos_validados:
            key1 = (rf["equipo_a"], rf["equipo_b"])
            key2 = (rf["equipo_b"], rf["equipo_a"])
            dict_fijos[key1] = (rf["goles_a"], rf["goles_b"])
            dict_fijos[key2] = (rf["goles_b"], rf["goles_a"])

    for j in [1, 2, 3]:
        partidos_jornada = [p for p in fixture if p["jornada"] == j]
        tabla_pre_jornada = tabla_actual.copy()
        
        # Paso 1: Generar ambos marcadores de la jornada partiendo del mismo estado informativo
        resultados_jornada = []
        for p in partidos_jornada:
            eq_a = p["equipo_a"]
            eq_b = p["equipo_b"]
            
            if resultados_fijos is not None:
                g_a, g_b = dict_fijos[(eq_a, eq_b)]
                res_partido = {
                    "jornada": j,
                    "equipo_a": eq_a,
                    "equipo_b": eq_b,
                    "goles_a": g_a,
                    "goles_b": g_b,
                    "lambda_a": None,
                    "lambda_b": None,
                    "condicion": "Determinista (Marcador fijo)"
                }
            else:
                res_sim = simular_partido(
                    eq_a,
                    eq_b,
                    rng,
                    df_master_teams,
                    host_advantage_elo=host_advantage_elo,
                )
                res_partido = {
                    "jornada": j,
                    "equipo_a": eq_a,
                    "equipo_b": eq_b,
                    "goles_a": res_sim["goles_a"],
                    "goles_b": res_sim["goles_b"],
                    "lambda_a": res_sim["lambda_a"],
                    "lambda_b": res_sim["lambda_b"],
                    "condicion": res_sim["condicion"]
                }
            
            resultados_jornada.append(res_partido)
            partidos_simulados.append(res_partido)
            partidos_por_jornada[j].append(res_partido)
        
        # Paso 2: Recién tras generar los dos marcadores, actualizar la tabla con ambos
        for res_p in resultados_jornada:
            tabla_actual = actualizar_tabla_con_partido(
                tabla_actual,
                res_p["equipo_a"],
                res_p["equipo_b"],
                res_p["goles_a"],
                res_p["goles_b"]
            )
        
        snapshots[f"tabla_post_jornada_{j}"] = tabla_actual.copy()
        if j < 3:
            snapshots[f"tabla_pre_jornada_{j+1}"] = tabla_actual.copy()
            
    tabla_final = ordenar_tabla_grupo_completa(tabla_actual, partidos_simulados, df_master_teams)
    
    return {
        "equipos": eqs,
        "partidos": partidos_simulados,
        "partidos_por_jornada": partidos_por_jornada,
        "snapshots": snapshots,
        "tabla_final": tabla_final,
        "host_advantage_elo": float(host_advantage_elo),
    }

