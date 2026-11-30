"""
src/simulacion_torneo.py
------------------------
Motor reutilizable para elevar la simulación desde un único grupo a la fase
de grupos completa de los formatos de 48 y 64 equipos.

Responsabilidades:
- construir una estructura de grupos a partir de un DataFrame;
- simular todos los grupos reutilizando src.simulacion_grupos.simular_grupo;
- aplicar la clasificación del formato 48 (1º, 2º y 8 mejores terceros);
- aplicar la clasificación del formato 64 (1º y 2º);
- ordenar los terceros del formato 48;
- construir contextos temporales de la Jornada 3 para estudiar dependencia
  intergrupal cuando se proveen bloques de cierre simultáneo.

Además incorpora las decisiones metodológicas fijadas para Notebook 03:
- cronología empírica de J3 derivada del fixture oficial 2026;
- sensibilidad estructural del formato 48 mediante múltiples sorteos válidos de los mismos 48 participantes;
- expansión 64 por cupos proporcionales (restos mayores) + Elo dentro de confederación;
- sensibilidad 64 con las 16 mejores selecciones no clasificadas por Elo;
- cuatro bombos de 16 basados en el Ranking FIFA del 19/11/2025;
- anfitriones Canadá, México y USA colocados automáticamente en el Bombo 1;
- sorteo reproducible con restricciones por confederación y múltiples realizaciones.

Los datos empíricos (fixture, Elo, rankings, candidatos) se reciben como DataFrames: este
módulo no descarga ni inventa valores.
"""

from __future__ import annotations

from typing import Iterable
import numpy as np
import pandas as pd

from src.modelo_partido import DEFAULT_HOST_ADVANTAGE_ELO
from src.simulacion_grupos import simular_grupo, obtener_fifa_rank


def construir_grupos_desde_dataframe(
    df_grupos: pd.DataFrame,
    group_col: str = "group",
    team_col: str = "team_name",
    slot_col: str = "slot_in_group",
) -> dict[str, list[str]]:
    """Construye {grupo: [slot1, slot2, slot3, slot4]} a partir de un DataFrame."""
    requeridas = {group_col, team_col, slot_col}
    faltantes = requeridas - set(df_grupos.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas requeridas en df_grupos: {sorted(faltantes)}")

    df = df_grupos[[group_col, team_col, slot_col]].copy()

    if df[[group_col, team_col, slot_col]].isna().any().any():
        raise ValueError("df_grupos contiene valores nulos en grupo, equipo o slot.")

    if df[team_col].astype(str).str.strip().duplicated().any():
        duplicados = (
            df.loc[df[team_col].astype(str).str.strip().duplicated(keep=False), team_col]
            .astype(str)
            .str.strip()
            .tolist()
        )
        raise ValueError(f"Hay equipos repetidos entre grupos: {duplicados}")

    grupos: dict[str, list[str]] = {}
    for grupo, sub in df.groupby(group_col, sort=True):
        sub = sub.copy()
        slots = sorted(sub[slot_col].astype(int).tolist())
        if slots != [1, 2, 3, 4]:
            raise ValueError(
                f"El grupo {grupo} debe tener exactamente slots 1,2,3,4. Recibidos: {slots}"
            )
        equipos = (
            sub.assign(_slot=sub[slot_col].astype(int))
            .sort_values("_slot")[team_col]
            .astype(str)
            .str.strip()
            .tolist()
        )
        if len(set(equipos)) != 4:
            raise ValueError(f"El grupo {grupo} contiene equipos duplicados: {equipos}")
        grupos[str(grupo)] = equipos

    return grupos


def validar_estructura_grupos(
    grupos: dict[str, list[str]],
    cantidad_grupos_esperada: int | None = None,
    cantidad_equipos_esperada: int | None = None,
) -> None:
    """Valida cantidad de grupos/equipos, grupos de 4 y unicidad de participantes."""
    if not isinstance(grupos, dict) or len(grupos) == 0:
        raise ValueError("'grupos' debe ser un diccionario no vacío.")

    if cantidad_grupos_esperada is not None and len(grupos) != cantidad_grupos_esperada:
        raise ValueError(
            f"Se esperaban {cantidad_grupos_esperada} grupos y se recibieron {len(grupos)}."
        )

    todos: list[str] = []
    for nombre_grupo, equipos in grupos.items():
        if len(equipos) != 4:
            raise ValueError(
                f"El grupo {nombre_grupo} debe tener 4 equipos. Recibidos: {len(equipos)}."
            )
        limpios = [str(e).strip() for e in equipos]
        if len(set(limpios)) != 4:
            raise ValueError(f"El grupo {nombre_grupo} contiene equipos duplicados.")
        todos.extend(limpios)

    if len(set(todos)) != len(todos):
        serie = pd.Series(todos)
        duplicados = serie[serie.duplicated(keep=False)].tolist()
        raise ValueError(f"Hay equipos presentes en más de un grupo: {duplicados}")

    if cantidad_equipos_esperada is not None and len(todos) != cantidad_equipos_esperada:
        raise ValueError(
            f"Se esperaban {cantidad_equipos_esperada} equipos y se recibieron {len(todos)}."
        )


def validar_equipos_en_master(
    grupos: dict[str, list[str]],
    df_master_teams: pd.DataFrame,
) -> None:
    """Comprueba que todos los equipos existan una vez en el master y tengan Elo + FIFA rank."""
    requeridas = {"team_name", "elo_rating_2026-06-10", "fifa_rank_2026-06-11"}
    faltantes = requeridas - set(df_master_teams.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas requeridas en df_master_teams: {sorted(faltantes)}")

    nombres_master = df_master_teams["team_name"].astype(str).str.strip()
    if nombres_master.duplicated().any():
        dups = nombres_master[nombres_master.duplicated(keep=False)].tolist()
        raise ValueError(f"Hay team_name duplicados en df_master_teams: {dups}")

    mapa = {n.lower(): i for i, n in enumerate(nombres_master)}
    for grupo, equipos in grupos.items():
        for eq in equipos:
            k = str(eq).strip().lower()
            if k not in mapa:
                raise ValueError(f"El equipo '{eq}' del grupo {grupo} no existe en df_master_teams.")
            fila = df_master_teams.iloc[mapa[k]]
            if pd.isna(fila["elo_rating_2026-06-10"]):
                raise ValueError(f"Elo nulo para '{eq}'.")
            if pd.isna(fila["fifa_rank_2026-06-11"]):
                raise ValueError(f"Ranking FIFA nulo para '{eq}'.")


def simular_todos_los_grupos(
    grupos: dict[str, list[str]],
    rng: np.random.Generator,
    df_master_teams: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict[str, dict]:
    """Simula cada grupo una sola vez reutilizando el motor validado de Notebook 02."""
    if rng is None:
        raise ValueError("Se requiere un np.random.Generator.")

    validar_estructura_grupos(grupos)
    validar_equipos_en_master(grupos, df_master_teams)

    resultados: dict[str, dict] = {}
    for grupo in grupos:
        resultados[grupo] = simular_grupo(
            grupos[grupo],
            rng=rng,
            df_master_teams=df_master_teams,
            host_advantage_elo=host_advantage_elo,
        )
    return resultados


def ordenar_terceros_48(
    resultados_grupos: dict[str, dict],
    df_master_teams: pd.DataFrame,
) -> pd.DataFrame:
    """
    Ordena terceros con PTS desc -> DG desc -> GF desc -> Ranking FIFA asc.

    El criterio disciplinario/fair play no se modela, en coherencia con la
    simplificación ya adoptada en Notebook 02.
    """
    filas = []
    for grupo, resultado in resultados_grupos.items():
        tabla = resultado["tabla_final"]
        if "posicion" not in tabla.columns:
            raise KeyError(f"La tabla final del grupo {grupo} no contiene 'posicion'.")
        tercero = tabla.loc[tabla["posicion"] == 3]
        if len(tercero) != 1:
            raise ValueError(
                f"El grupo {grupo} debe tener exactamente un tercero; se encontraron {len(tercero)}."
            )
        row = tercero.iloc[0]
        equipo = row["equipo"]
        filas.append({
            "group": grupo,
            "equipo": equipo,
            "PTS": int(row["PTS"]),
            "DG": int(row["DG"]),
            "GF": int(row["GF"]),
            "GC": int(row["GC"]),
            "fifa_rank": obtener_fifa_rank(equipo, df_master_teams),
        })

    if len(filas) == 0:
        return pd.DataFrame(columns=[
            "rank_tercero", "group", "equipo", "PTS", "DG", "GF", "GC", "fifa_rank"
        ])

    df = pd.DataFrame(filas)
    df = df.sort_values(
        ["PTS", "DG", "GF", "fifa_rank", "group"],
        ascending=[False, False, False, True, True],
        kind="mergesort",
    ).reset_index(drop=True)
    df.insert(0, "rank_tercero", np.arange(1, len(df) + 1))
    return df


def clasificar_formato_48(
    resultados_grupos: dict[str, dict],
    df_master_teams: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clasifica 12 primeros + 12 segundos + 8 mejores terceros = 32."""
    if len(resultados_grupos) != 12:
        raise ValueError(
            f"El formato de 48 requiere 12 grupos. Se recibieron {len(resultados_grupos)}."
        )

    filas = []
    for grupo, resultado in resultados_grupos.items():
        tabla = resultado["tabla_final"]
        for posicion in (1, 2):
            sel = tabla.loc[tabla["posicion"] == posicion]
            if len(sel) != 1:
                raise ValueError(
                    f"Grupo {grupo}: no se pudo identificar exactamente un equipo en posición {posicion}."
                )
            equipo = sel.iloc[0]["equipo"]
            filas.append({
                "group": grupo,
                "equipo": equipo,
                "posicion_grupo": posicion,
                "via_clasificacion": "primero" if posicion == 1 else "segundo",
                "rank_tercero": pd.NA,
            })

    terceros = ordenar_terceros_48(resultados_grupos, df_master_teams)
    for _, row in terceros.head(8).iterrows():
        filas.append({
            "group": row["group"],
            "equipo": row["equipo"],
            "posicion_grupo": 3,
            "via_clasificacion": "mejor_tercero",
            "rank_tercero": int(row["rank_tercero"]),
        })

    clasificados = pd.DataFrame(filas)
    if len(clasificados) != 32:
        raise AssertionError(f"El formato 48 debe producir 32 clasificados; produjo {len(clasificados)}.")
    if clasificados["equipo"].duplicated().any():
        raise AssertionError("Hay equipos duplicados entre los clasificados del formato 48.")
    return clasificados.reset_index(drop=True), terceros


def clasificar_formato_64(resultados_grupos: dict[str, dict]) -> pd.DataFrame:
    """Clasifica primero y segundo de cada uno de los 16 grupos = 32."""
    if len(resultados_grupos) != 16:
        raise ValueError(
            f"El formato de 64 requiere 16 grupos. Se recibieron {len(resultados_grupos)}."
        )

    filas = []
    for grupo, resultado in resultados_grupos.items():
        tabla = resultado["tabla_final"]
        for posicion in (1, 2):
            sel = tabla.loc[tabla["posicion"] == posicion]
            if len(sel) != 1:
                raise ValueError(
                    f"Grupo {grupo}: no se pudo identificar exactamente un equipo en posición {posicion}."
                )
            filas.append({
                "group": grupo,
                "equipo": sel.iloc[0]["equipo"],
                "posicion_grupo": posicion,
                "via_clasificacion": "primero" if posicion == 1 else "segundo",
            })

    clasificados = pd.DataFrame(filas)
    if len(clasificados) != 32:
        raise AssertionError(f"El formato 64 debe producir 32 clasificados; produjo {len(clasificados)}.")
    if clasificados["equipo"].duplicated().any():
        raise AssertionError("Hay equipos duplicados entre los clasificados del formato 64.")
    return clasificados.reset_index(drop=True)


def validar_bloques_cierre(
    bloques_cierre: list[list[str]],
    grupos: Iterable[str],
) -> None:
    """Valida bloques de grupos que terminan simultáneamente su Jornada 3."""
    grupos_esperados = list(grupos)
    planos = [g for bloque in bloques_cierre for g in bloque]

    if any(len(b) == 0 for b in bloques_cierre):
        raise ValueError("No puede haber bloques de cierre vacíos.")
    if len(planos) != len(set(planos)):
        raise ValueError("Un grupo aparece más de una vez en bloques_cierre.")
    if set(planos) != set(grupos_esperados):
        faltan = set(grupos_esperados) - set(planos)
        sobran = set(planos) - set(grupos_esperados)
        raise ValueError(
            f"bloques_cierre no cubre exactamente los grupos. Faltan={sorted(faltan)}, sobran={sorted(sobran)}"
        )


def construir_contextos_jornada3_48(
    resultados_grupos: dict[str, dict],
    bloques_cierre: list[list[str]],
    df_master_teams: pd.DataFrame,
) -> dict[str, dict]:
    """
    Construye el estado informativo disponible antes de J3 de cada grupo.

    Guarda grupos ya finalizados, terceros conocidos y tabla propia pre-J3.
    No clasifica incentivos todavía: prepara insumos para métricas posteriores.
    """
    if len(resultados_grupos) != 12:
        raise ValueError("Los contextos intergrupales del formato 48 requieren 12 grupos.")

    validar_bloques_cierre(bloques_cierre, resultados_grupos.keys())
    contextos: dict[str, dict] = {}
    finalizados: list[str] = []

    for idx_bloque, bloque in enumerate(bloques_cierre, start=1):
        if finalizados:
            subset = {g: resultados_grupos[g] for g in finalizados}
            terceros_previos = ordenar_terceros_48(subset, df_master_teams)
        else:
            terceros_previos = pd.DataFrame(columns=[
                "rank_tercero", "group", "equipo", "PTS", "DG", "GF", "GC", "fifa_rank"
            ])

        for grupo in bloque:
            snapshots = resultados_grupos[grupo]["snapshots"]
            if "tabla_pre_jornada_3" not in snapshots:
                raise KeyError(f"Falta snapshot tabla_pre_jornada_3 en grupo {grupo}.")
            contextos[grupo] = {
                "bloque_cierre": idx_bloque,
                "grupos_finalizados_antes": tuple(finalizados),
                "cantidad_grupos_finalizados_antes": len(finalizados),
                "terceros_conocidos_antes": terceros_previos.copy(),
                "tabla_pre_jornada_3": snapshots["tabla_pre_jornada_3"].copy(),
            }
        finalizados.extend(bloque)

    return contextos


def simular_formato_48(
    grupos: dict[str, list[str]],
    rng: np.random.Generator,
    df_master_teams: pd.DataFrame,
    bloques_cierre: list[list[str]] | None = None,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Simula los 12 grupos del formato 48 y determina los 32 clasificados."""
    validar_estructura_grupos(grupos, cantidad_grupos_esperada=12, cantidad_equipos_esperada=48)
    resultados = simular_todos_los_grupos(
        grupos,
        rng,
        df_master_teams,
        host_advantage_elo=host_advantage_elo,
    )
    clasificados, terceros = clasificar_formato_48(resultados, df_master_teams)

    salida = {
        "formato": 48,
        "resultados_grupos": resultados,
        "tabla_terceros": terceros,
        "clasificados_32": clasificados,
        "host_advantage_elo": float(host_advantage_elo),
    }
    if bloques_cierre is not None:
        salida["contextos_jornada3"] = construir_contextos_jornada3_48(
            resultados, bloques_cierre, df_master_teams
        )
    return salida


def simular_formato_64(
    grupos: dict[str, list[str]],
    rng: np.random.Generator,
    df_master_teams: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Simula 16 grupos de 4 y clasifica primero/segundo de cada uno."""
    validar_estructura_grupos(grupos, cantidad_grupos_esperada=16, cantidad_equipos_esperada=64)
    resultados = simular_todos_los_grupos(
        grupos,
        rng,
        df_master_teams,
        host_advantage_elo=host_advantage_elo,
    )
    clasificados = clasificar_formato_64(resultados)
    return {
        "formato": 64,
        "resultados_grupos": resultados,
        "clasificados_32": clasificados,
        "host_advantage_elo": float(host_advantage_elo),
    }

# -----------------------------------------------------------------------------
# Decisiones empíricas y contrafactuales fijadas para Notebook 03
# -----------------------------------------------------------------------------

HOSTS_2026 = ("Canada", "Mexico", "USA")
CONFEDERACIONES_FIFA = ("AFC", "CAF", "CONCACAF", "CONMEBOL", "OFC", "UEFA")


def construir_bloques_jornada3_desde_fixture(
    df_fixture: pd.DataFrame,
    group_col: str = "group",
    matchday_col: str = "matchday",
    datetime_col: str = "kickoff_datetime_utc",
) -> tuple[list[list[str]], pd.DataFrame]:
    """
    Deriva la cronología empírica de la Jornada 3 desde el fixture oficial.

    Dos grupos quedan en el mismo bloque únicamente si sus dos partidos de J3
    comienzan exactamente en el mismo instante UTC. Para el análisis de información
    previa se usa el horario de *kick-off* (no una hora de finalización estimada).

    Devuelve:
    - bloques: lista ordenada de listas de grupos;
    - cronologia: una fila por grupo con horario UTC y orden temporal.
    """
    requeridas = {group_col, matchday_col, datetime_col}
    faltantes = requeridas - set(df_fixture.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas del fixture: {sorted(faltantes)}")

    j3 = df_fixture.loc[df_fixture[matchday_col] == 3, [group_col, datetime_col]].copy()
    if j3.empty:
        raise ValueError("El fixture no contiene partidos de Jornada 3.")

    j3[datetime_col] = pd.to_datetime(j3[datetime_col], utc=True, errors="raise")
    filas = []
    for grupo, sub in j3.groupby(group_col, sort=False):
        if len(sub) != 2:
            raise ValueError(
                f"El grupo {grupo} debe tener exactamente 2 partidos en J3; recibió {len(sub)}."
            )
        tiempos = sub[datetime_col].drop_duplicates().tolist()
        if len(tiempos) != 1:
            raise ValueError(
                f"Los dos partidos de J3 del grupo {grupo} no tienen el mismo kick-off UTC: {tiempos}"
            )
        filas.append({"group": str(grupo), "kickoff_datetime_utc": tiempos[0]})

    cron = pd.DataFrame(filas).sort_values(
        ["kickoff_datetime_utc", "group"], kind="mergesort"
    ).reset_index(drop=True)

    bloques: list[list[str]] = []
    orden_por_grupo: dict[str, int] = {}
    for idx, (_, sub) in enumerate(cron.groupby("kickoff_datetime_utc", sort=True), start=1):
        bloque = sorted(sub["group"].astype(str).tolist())
        bloques.append(bloque)
        for g in bloque:
            orden_por_grupo[g] = idx

    cron["bloque_temporal"] = cron["group"].map(orden_por_grupo).astype(int)
    cron["cantidad_grupos_finalizados_antes"] = cron["bloque_temporal"].map(
        lambda b: sum(len(x) for x in bloques[: b - 1])
    )
    cron["grupos_mismo_bloque"] = cron["bloque_temporal"].map(
        lambda b: ",".join(bloques[b - 1])
    )
    return bloques, cron



# -----------------------------------------------------------------------------
# Sorteos alternativos del formato 48 para sensibilidad estructural
# -----------------------------------------------------------------------------

HOST_GROUPS_48 = {"Mexico": "A", "Canada": "B", "USA": "D"}
PATHWAY_1_GROUPS_48 = frozenset({"D", "E", "F", "G", "H", "I"})
PATHWAY_2_GROUPS_48 = frozenset({"A", "B", "C", "J", "K", "L"})


def _slot_48_por_grupo_y_bombo(group: str, pot: int) -> int:
    """Patrón oficial de posiciones del Appendix B del sorteo FIFA 2026."""
    group = str(group).upper().strip()
    pot = int(pot)
    if group not in list("ABCDEFGHIJKL"):
        raise ValueError(f"Grupo 48 inválido: {group}")
    if pot not in (1, 2, 3, 4):
        raise ValueError(f"Bombo inválido: {pot}")
    if pot == 1:
        return 1
    if group in {"A", "D", "G", "J"}:
        return {2: 3, 3: 2, 4: 4}[pot]
    if group in {"B", "E", "H", "K"}:
        return {2: 4, 3: 3, 4: 2}[pot]
    return {2: 2, 3: 4, 4: 3}[pot]


def _confeds_restriccion_sorteo_48(draw_entry: str, confederation: str) -> tuple[str, ...]:
    """Confederaciones que FIFA debía considerar al ubicar una entrada del sorteo.

    Los ganadores reales de los play-offs conservan la restricción de la entrada
    que se sorteó en diciembre de 2025. Esto evita usar retrospectivamente sólo
    la confederación del ganador conocido.
    """
    entry = str(draw_entry).strip()
    conf = str(confederation).upper().strip()
    if entry.startswith("UEFA Play-Off"):
        return ("UEFA",)
    if entry == "FIFA Play-Off 1":
        return ("CAF", "CONCACAF", "OFC")
    if entry == "FIFA Play-Off 2":
        return ("AFC", "CONCACAF", "CONMEBOL")
    return (conf,)


def construir_bombos_48(df_master_48: pd.DataFrame) -> pd.DataFrame:
    """Reconstruye los cuatro bombos del sorteo 2026 con los 48 clasificados reales.

    Los seis ganadores de play-offs mantienen el bombo y la identidad de la
    entrada que ocupaban en el sorteo oficial mediante draw_entry_2026.
    """
    requeridas = {
        "team_name", "confederation", "host",
        "draw_pot_2026", "draw_entry_2026",
    }
    faltantes = requeridas - set(df_master_48.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas para construir bombos 48: {sorted(faltantes)}")
    if len(df_master_48) != 48 or df_master_48["team_name"].nunique() != 48:
        raise ValueError("Se requieren exactamente los 48 participantes reales únicos.")

    x = df_master_48.copy()
    x["team_name"] = x["team_name"].astype(str).str.strip()
    x["confederation"] = x["confederation"].astype(str).str.upper().str.strip()
    x["pot"] = pd.to_numeric(x["draw_pot_2026"], errors="raise").astype(int)
    if not x["pot"].isin([1, 2, 3, 4]).all():
        raise ValueError("draw_pot_2026 debe contener únicamente bombos 1-4.")

    if x.groupby("pot").size().to_dict() != {1: 12, 2: 12, 3: 12, 4: 12}:
        raise ValueError("Los bombos reales de 48 deben contener exactamente 12 entradas cada uno.")

    filas = []
    for pot, sub in x.groupby("pot", sort=True):
        sub = sub.sort_values(["team_name"], kind="mergesort")
        for orden, row in enumerate(sub.itertuples(index=False), start=1):
            confs = _confeds_restriccion_sorteo_48(
                getattr(row, "draw_entry_2026"),
                getattr(row, "confederation"),
            )
            filas.append({
                "pot": int(pot),
                "order_in_pot": int(orden),
                "team_name": str(getattr(row, "team_name")),
                "confederation": str(getattr(row, "confederation")),
                "host": bool(getattr(row, "host")),
                "draw_entry_2026": str(getattr(row, "draw_entry_2026")),
                "constraint_confederations": "|".join(confs),
            })

    out = pd.DataFrame(filas)
    for host, grupo in HOST_GROUPS_48.items():
        fila = out.loc[out["team_name"] == host]
        if len(fila) != 1 or int(fila.iloc[0]["pot"]) != 1:
            raise AssertionError(f"{host} debe estar exactamente una vez en Bombo 1.")
    return out.sort_values(["pot", "order_in_pot"]).reset_index(drop=True)


def _confs_registro_48(registro: dict) -> set[str]:
    raw = registro.get("constraint_confederations")
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return {str(registro["confederation"]).upper().strip()}
    return {x.strip().upper() for x in str(raw).split("|") if x.strip()}


def _compatible_registro_48(registro: dict, actuales: list[dict], max_uefa: int = 2) -> bool:
    nuevas = _confs_registro_48(registro)
    actuales_sets = [_confs_registro_48(x) for x in actuales]

    uefa_actuales = sum("UEFA" in c for c in actuales_sets)
    if "UEFA" in nuevas and uefa_actuales >= max_uefa:
        return False

    for conf in nuevas:
        if conf == "UEFA":
            continue
        if any(conf in c for c in actuales_sets):
            return False
    return True


def _asignar_bombo_48(
    equipos_pot: list[dict],
    grupos_estado: dict[str, list[dict]],
    rng: np.random.Generator,
    max_uefa: int = 2,
) -> bool:
    """Matching aleatorizado para un bombo del redraw de 48."""
    pot = int(equipos_pot[0]["pot"])
    grupos = [g for g in grupos_estado if len(grupos_estado[g]) == pot - 1]
    if len(grupos) != len(equipos_pot):
        return False

    equipos = list(equipos_pot)
    orden_equipos = [int(i) for i in rng.permutation(len(equipos))]
    preferencias: dict[int, list[str]] = {}

    for i, team in enumerate(equipos):
        compatibles = [
            g for g in grupos
            if _compatible_registro_48(team, grupos_estado[g], max_uefa=max_uefa)
        ]
        if not compatibles:
            return False
        perm = rng.permutation(len(compatibles))
        preferencias[i] = [compatibles[int(j)] for j in perm]

    match_grupo: dict[str, int] = {}

    def aumentar(i_equipo: int, vistos: set[str]) -> bool:
        for g in preferencias[i_equipo]:
            if g in vistos:
                continue
            vistos.add(g)
            if g not in match_grupo or aumentar(match_grupo[g], vistos):
                match_grupo[g] = i_equipo
                return True
        return False

    for i in orden_equipos:
        if not aumentar(i, set()):
            return False

    if len(match_grupo) != len(grupos):
        return False
    for g, i in match_grupo.items():
        grupos_estado[g].append(equipos[i])
    return True


def _pathway_48(group: str) -> int:
    g = str(group).upper().strip()
    if g in PATHWAY_1_GROUPS_48:
        return 1
    if g in PATHWAY_2_GROUPS_48:
        return 2
    raise ValueError(f"Grupo fuera de pathways 48: {group}")


def validar_sorteo_48(
    detalle_sorteo: pd.DataFrame,
    min_uefa: int = 1,
    max_uefa: int = 2,
) -> None:
    """Valida un redraw estructural de los 48 participantes reales."""
    requeridas = {
        "group", "slot_in_group", "pot", "team_name", "confederation",
        "draw_entry_2026", "constraint_confederations",
    }
    faltantes = requeridas - set(detalle_sorteo.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas del sorteo 48: {sorted(faltantes)}")
    if len(detalle_sorteo) != 48 or detalle_sorteo["team_name"].nunique() != 48:
        raise ValueError("El detalle 48 debe contener 48 equipos únicos.")
    if set(detalle_sorteo["group"].astype(str)) != set("ABCDEFGHIJKL"):
        raise ValueError("El redraw 48 debe contener exactamente los grupos A-L.")

    for host, group in HOST_GROUPS_48.items():
        sub = detalle_sorteo.loc[detalle_sorteo["team_name"] == host]
        if len(sub) != 1:
            raise ValueError(f"{host} no aparece exactamente una vez.")
        row = sub.iloc[0]
        if str(row["group"]) != group or int(row["slot_in_group"]) != 1:
            raise ValueError(f"{host} debe permanecer en {group}1.")

    for g, sub in detalle_sorteo.groupby("group", sort=True):
        if sorted(sub["pot"].astype(int).tolist()) != [1, 2, 3, 4]:
            raise ValueError(f"Grupo {g}: debe contener exactamente un equipo de cada bombo.")
        if sorted(sub["slot_in_group"].astype(int).tolist()) != [1, 2, 3, 4]:
            raise ValueError(f"Grupo {g}: posiciones 1-4 inválidas.")
        for row in sub.itertuples(index=False):
            esperado = _slot_48_por_grupo_y_bombo(g, int(row.pot))
            if int(row.slot_in_group) != esperado:
                raise ValueError(
                    f"Grupo {g}, bombo {row.pot}: slot {row.slot_in_group}, esperado {esperado}."
                )

        records = sub.to_dict("records")
        for i in range(len(records)):
            ci = _confs_registro_48(records[i])
            for j in range(i + 1, len(records)):
                cj = _confs_registro_48(records[j])
                repetidas_no_uefa = (ci & cj) - {"UEFA"}
                if repetidas_no_uefa:
                    raise ValueError(
                        f"Grupo {g}: conflicto de confederación potencial {sorted(repetidas_no_uefa)}."
                    )
        n_uefa = sum("UEFA" in _confs_registro_48(r) for r in records)
        if not (min_uefa <= n_uefa <= max_uefa):
            raise ValueError(f"Grupo {g}: cantidad UEFA inválida ({n_uefa}).")

    mapa = detalle_sorteo.set_index("team_name")["group"].astype(str).to_dict()
    if _pathway_48(mapa["Spain"]) == _pathway_48(mapa["Argentina"]):
        raise ValueError("Spain y Argentina deben quedar en pathways opuestos.")
    if _pathway_48(mapa["France"]) == _pathway_48(mapa["England"]):
        raise ValueError("France e England deben quedar en pathways opuestos.")




def _generar_sorteo_valido_inicial_48(
    df_bombos: pd.DataFrame,
    rng: np.random.Generator,
    max_attempts: int = 1000,
    min_uefa: int = 1,
    max_uefa: int = 2,
) -> tuple[dict[str, list[str]], pd.DataFrame]:
    """Genera un redraw válido y reproducible de los mismos 48 participantes.

    Procedimiento de muestreo:
    - fija México A1, Canadá B1 y USA D1;
    - permuta aleatoriamente los otros nueve cabezas de serie;
    - exige Spain/Argentina y France/England en pathways opuestos;
    - asigna cada uno de los Bombos 2-4 mediante matching bipartito
      aleatorizado bajo las restricciones confederativas;
    - conserva el patrón oficial de slots por grupo/bombo.

    El objetivo es producir muchas composiciones válidas de manera eficiente.
    Este algoritmo induce su propia distribución sobre sorteos válidos: NO se
    afirma que sea uniforme ni que reproduzca exactamente el mecanismo
    secuencial/skip usado por FIFA en el sorteo real. Esa distinción es una
    decisión metodológica explícita de la sensibilidad estructural.
    """
    if rng is None:
        raise ValueError("Se requiere un np.random.Generator.")
    req = {
        "pot", "team_name", "confederation", "host",
        "draw_entry_2026", "constraint_confederations",
    }
    faltantes = req - set(df_bombos.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de bombos 48: {sorted(faltantes)}")
    for pot in (1, 2, 3, 4):
        if len(df_bombos.loc[df_bombos["pot"] == pot]) != 12:
            raise ValueError(f"El bombo {pot} debe tener exactamente 12 equipos.")

    labels = list("ABCDEFGHIJKL")
    records_by_pot = {
        pot: df_bombos.loc[df_bombos["pot"] == pot].to_dict("records")
        for pot in (1, 2, 3, 4)
    }

    for _attempt in range(max_attempts):
        estado: dict[str, list[dict]] = {g: [] for g in labels}

        pot1 = {r["team_name"]: r for r in records_by_pot[1]}
        try:
            for host, group in HOST_GROUPS_48.items():
                estado[group].append(pot1[host])
        except KeyError as exc:
            raise ValueError(f"Falta anfitrión en Bombo 1: {exc}") from exc

        restantes_p1 = [
            r for r in records_by_pot[1] if r["team_name"] not in HOST_GROUPS_48
        ]
        grupos_libres = [g for g in labels if g not in set(HOST_GROUPS_48.values())]
        perm = [restantes_p1[int(i)] for i in rng.permutation(len(restantes_p1))]
        for g, team in zip(grupos_libres, perm):
            estado[g].append(team)

        mapa_p1 = {
            teams[0]["team_name"]: g for g, teams in estado.items() if teams
        }
        if _pathway_48(mapa_p1["Spain"]) == _pathway_48(mapa_p1["Argentina"]):
            continue
        if _pathway_48(mapa_p1["France"]) == _pathway_48(mapa_p1["England"]):
            continue

        success = True
        for pot in (2, 3, 4):
            if not _asignar_bombo_48(
                records_by_pot[pot], estado, rng, max_uefa=max_uefa
            ):
                success = False
                break
        if not success:
            continue

        if any(
            not (
                min_uefa
                <= sum("UEFA" in _confs_registro_48(x) for x in teams)
                <= max_uefa
            )
            for teams in estado.values()
        ):
            continue

        filas = []
        for g in labels:
            por_pot = {int(x["pot"]): x for x in estado[g]}
            for pot in (1, 2, 3, 4):
                x = por_pot[pot]
                filas.append({
                    "group": g,
                    "slot_in_group": _slot_48_por_grupo_y_bombo(g, pot),
                    "pot": pot,
                    "team_name": x["team_name"],
                    "confederation": x["confederation"],
                    "host": bool(x["host"]),
                    "draw_entry_2026": x["draw_entry_2026"],
                    "constraint_confederations": x["constraint_confederations"],
                })

        detalle = pd.DataFrame(filas).sort_values(
            ["group", "slot_in_group"], kind="mergesort"
        ).reset_index(drop=True)
        validar_sorteo_48(detalle, min_uefa=min_uefa, max_uefa=max_uefa)
        grupos = construir_grupos_desde_dataframe(detalle)
        return grupos, detalle

    raise RuntimeError(
        f"No se pudo generar un redraw 48 válido en {max_attempts} intentos."
    )


def _grupo_valido_asignacion_48(asignacion: dict[tuple[int, str], dict], group: str) -> bool:
    records = [asignacion[(pot, group)] for pot in (1, 2, 3, 4)]
    for i in range(4):
        ci = _confs_registro_48(records[i])
        for j in range(i + 1, 4):
            cj = _confs_registro_48(records[j])
            if (ci & cj) - {"UEFA"}:
                return False
    n_uefa = sum("UEFA" in _confs_registro_48(r) for r in records)
    return 1 <= n_uefa <= 2


def _pathways_validos_asignacion_48(asignacion: dict[tuple[int, str], dict]) -> bool:
    mapa = {
        asignacion[(1, g)]["team_name"]: g
        for g in list("ABCDEFGHIJKL")
    }
    return (
        _pathway_48(mapa["Spain"]) != _pathway_48(mapa["Argentina"])
        and _pathway_48(mapa["France"]) != _pathway_48(mapa["England"])
    )


def _uniformizar_sorteo_48_mcmc(
    detalle_inicial: pd.DataFrame,
    rng: np.random.Generator,
    n_steps: int,
) -> tuple[pd.DataFrame, dict]:
    """Aproxima la distribución uniforme sobre sorteos 48 válidos.

    Se usa una cadena de Markov con propuestas simétricas (swaps/ciclos dentro
    de bombos y swaps dobles entre dos bombos). Una propuesta válida se acepta
    siempre y una inválida se rechaza. Por simetría, la distribución uniforme
    sobre el espacio conectado de asignaciones válidas es estacionaria.

    La uniformidad es por lo tanto un objetivo MCMC, no una afirmación de que
    el mecanismo FIFA real sea uniforme. El mezclado se valida empíricamente en
    Notebook 03 antes de las corridas finales.
    """
    if n_steps <= 0:
        raise ValueError("n_steps debe ser positivo para uniformizar el sorteo 48.")

    groups = list("ABCDEFGHIJKL")
    movable_p1 = [g for g in groups if g not in set(HOST_GROUPS_48.values())]
    asignacion = {}
    for row in detalle_inicial.to_dict("records"):
        asignacion[(int(row["pot"]), str(row["group"]))] = dict(row)

    accepted = 0

    def proposal_ok(affected: set[str], touches_p1: bool) -> bool:
        if not all(_grupo_valido_asignacion_48(asignacion, g) for g in affected):
            return False
        return (not touches_p1) or _pathways_validos_asignacion_48(asignacion)

    for _ in range(int(n_steps)):
        # Mezcla de movimientos simétricos para mejorar conectividad/mixing.
        if float(rng.random()) < 0.82:
            pot = int(rng.integers(1, 5))
            eligible = movable_p1 if pot == 1 else groups
            k = int(rng.choice(np.array([2, 3, 4]), p=np.array([0.62, 0.28, 0.10])))
            chosen = [eligible[int(i)] for i in rng.choice(len(eligible), size=k, replace=False)]
            old = [asignacion[(pot, g)] for g in chosen]
            direction = 1 if k == 2 or float(rng.random()) < 0.5 else -1
            new = old[-direction:] + old[:-direction] if direction == 1 else old[1:] + old[:1]
            for g, rec in zip(chosen, new):
                asignacion[(pot, g)] = rec
            if proposal_ok(set(chosen), pot == 1):
                accepted += 1
            else:
                for g, rec in zip(chosen, old):
                    asignacion[(pot, g)] = rec
        else:
            pots = [int(x) for x in rng.choice(np.array([1, 2, 3, 4]), size=2, replace=False)]
            eligible = movable_p1 if 1 in pots else groups
            chosen = [eligible[int(i)] for i in rng.choice(len(eligible), size=2, replace=False)]
            g1, g2 = chosen
            old = {(p, g): asignacion[(p, g)] for p in pots for g in chosen}
            for p in pots:
                asignacion[(p, g1)], asignacion[(p, g2)] = asignacion[(p, g2)], asignacion[(p, g1)]
            if proposal_ok(set(chosen), 1 in pots):
                accepted += 1
            else:
                for key, rec in old.items():
                    asignacion[key] = rec

    filas = []
    for g in groups:
        for pot in (1, 2, 3, 4):
            x = asignacion[(pot, g)]
            filas.append({
                "group": g,
                "slot_in_group": _slot_48_por_grupo_y_bombo(g, pot),
                "pot": pot,
                "team_name": x["team_name"],
                "confederation": x["confederation"],
                "host": bool(x["host"]),
                "draw_entry_2026": x["draw_entry_2026"],
                "constraint_confederations": x["constraint_confederations"],
            })
    detalle = pd.DataFrame(filas).sort_values(
        ["group", "slot_in_group"], kind="mergesort"
    ).reset_index(drop=True)
    validar_sorteo_48(detalle)
    diagnostics = {
        "sampler": "mcmc_uniform_target",
        "mcmc_steps": int(n_steps),
        "mcmc_accepted": int(accepted),
        "mcmc_acceptance_rate": float(accepted / n_steps),
    }
    detalle.attrs.update(diagnostics)
    return detalle, diagnostics


def sortear_grupos_48(
    df_bombos: pd.DataFrame,
    rng: np.random.Generator,
    max_attempts: int = 1000,
    min_uefa: int = 1,
    max_uefa: int = 2,
    uniform_steps: int = 5000,
) -> tuple[dict[str, list[str]], pd.DataFrame]:
    """Genera un redraw 48 con objetivo uniforme sobre asignaciones válidas.

    1) construye rápidamente un estado válido con el matching restringido;
    2) lo aleatoriza mediante una cadena MCMC de propuestas simétricas;
    3) devuelve el estado final, que aproxima la distribución uniforme objetivo.

    No reproduce el mecanismo Skip de FIFA. La cantidad de pasos por defecto se
    fija conservadoramente y se audita en Notebook 03 mediante convergencia entre
    cadenas, reproducibilidad e invariantes.
    """
    grupos0, detalle0 = _generar_sorteo_valido_inicial_48(
        df_bombos,
        rng,
        max_attempts=max_attempts,
        min_uefa=min_uefa,
        max_uefa=max_uefa,
    )
    detalle, diagnostics = _uniformizar_sorteo_48_mcmc(
        detalle0, rng, n_steps=uniform_steps
    )
    grupos = construir_grupos_desde_dataframe(detalle)
    return grupos, detalle


def generar_sorteos_48(
    df_bombos: pd.DataFrame,
    n_sorteos: int,
    seed: int,
    min_uefa: int = 1,
    max_uefa: int = 2,
    uniform_steps: int = 5000,
) -> list[dict]:
    """Genera múltiples redraws 48 válidos e independientes desde una seed raíz."""
    if not isinstance(n_sorteos, (int, np.integer)) or n_sorteos <= 0:
        raise ValueError("n_sorteos debe ser un entero positivo.")
    root_rng = np.random.default_rng(seed)
    salidas = []
    for i in range(1, n_sorteos + 1):
        seed_sorteo = int(
            root_rng.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32)
        )
        grupos, detalle = sortear_grupos_48(
            df_bombos,
            np.random.default_rng(seed_sorteo),
            min_uefa=min_uefa,
            max_uefa=max_uefa,
            uniform_steps=uniform_steps,
        )
        salidas.append({
            "sorteo_id": i,
            "seed_sorteo": seed_sorteo,
            "grupos": grupos,
            "detalle": detalle,
            "sampler": detalle.attrs.get("sampler"),
            "mcmc_steps": detalle.attrs.get("mcmc_steps"),
            "mcmc_acceptance_rate": detalle.attrs.get("mcmc_acceptance_rate"),
        })
    return salidas


def repartir_cupos_adicionales_restos_mayores(
    df_cupos: pd.DataFrame,
    plazas_adicionales: int = 16,
    confed_col: str = "confederation",
    direct_col: str = "direct_berths",
) -> pd.DataFrame:
    """
    Reparte plazas nuevas proporcionalmente a los cupos directos FIFA 2026.

    Usa el método de restos mayores (Hamilton): parte entera de cada cuota y luego
    asigna las plazas restantes por resto decimal descendente. Un eventual empate
    exacto de restos se resuelve alfabéticamente por confederación para mantener
    reproducibilidad.
    """
    if not isinstance(plazas_adicionales, (int, np.integer)) or plazas_adicionales <= 0:
        raise ValueError("plazas_adicionales debe ser un entero positivo.")

    requeridas = {confed_col, direct_col}
    faltantes = requeridas - set(df_cupos.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de cupos: {sorted(faltantes)}")

    df = df_cupos[[confed_col, direct_col]].copy()
    df[confed_col] = df[confed_col].astype(str).str.upper().str.strip()
    df[direct_col] = pd.to_numeric(df[direct_col], errors="raise")
    if (df[direct_col] < 0).any() or df[confed_col].duplicated().any():
        raise ValueError("Cupos directos inválidos o confederaciones duplicadas.")

    total_directos = float(df[direct_col].sum())
    if total_directos <= 0:
        raise ValueError("La suma de cupos directos debe ser positiva.")

    df["cuota_exacta"] = plazas_adicionales * df[direct_col] / total_directos
    df["parte_entera"] = np.floor(df["cuota_exacta"]).astype(int)
    df["resto"] = df["cuota_exacta"] - df["parte_entera"]
    df["additional_berths"] = df["parte_entera"]

    faltan = int(plazas_adicionales - df["additional_berths"].sum())
    if faltan < 0:
        raise AssertionError("La asignación por parte entera excedió las plazas disponibles.")

    orden_restos = df.sort_values(
        ["resto", confed_col], ascending=[False, True], kind="mergesort"
    ).index.tolist()
    for idx in orden_restos[:faltan]:
        df.loc[idx, "additional_berths"] += 1

    if int(df["additional_berths"].sum()) != plazas_adicionales:
        raise AssertionError("El reparto de plazas adicionales no suma el total solicitado.")

    return df.sort_values(confed_col).reset_index(drop=True)


def _ordenar_candidatos_por_elo(df: pd.DataFrame) -> pd.DataFrame:
    requeridas = {
        "team_name",
        "confederation",
        "elo_rating_2026-06-10",
        "fifa_rank_2026-06-11",
    }
    faltantes = requeridas - set(df.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de candidatos: {sorted(faltantes)}")
    x = df.copy()
    if x["team_name"].astype(str).str.strip().duplicated().any():
        raise ValueError("Hay candidatos duplicados por team_name.")
    return x.sort_values(
        ["elo_rating_2026-06-10", "fifa_rank_2026-06-11", "team_name"],
        ascending=[False, True, True],
        kind="mergesort",
    ).reset_index(drop=True)


def seleccionar_adicionales_por_confederacion(
    df_candidatos: pd.DataFrame,
    df_reparto: pd.DataFrame,
) -> pd.DataFrame:
    """
    Selecciona dentro de cada confederación las mejores no clasificadas por Elo.

    Desempate reproducible de Elo: mejor Ranking FIFA 11/06/2026 y luego nombre.
    """
    if "additional_berths" not in df_reparto.columns or "confederation" not in df_reparto.columns:
        raise KeyError("df_reparto debe contener 'confederation' y 'additional_berths'.")

    candidatos = _ordenar_candidatos_por_elo(df_candidatos)
    candidatos["confederation"] = candidatos["confederation"].astype(str).str.upper().str.strip()
    seleccionados = []

    for _, row in df_reparto.iterrows():
        conf = str(row["confederation"]).upper().strip()
        n = int(row["additional_berths"])
        if n <= 0:
            continue
        sub = candidatos.loc[candidatos["confederation"] == conf].copy()
        if len(sub) < n:
            raise ValueError(f"No hay suficientes candidatos de {conf}: se requieren {n}, hay {len(sub)}.")
        elegidos = sub.head(n).copy()
        elegidos["selection_rank_within_confed"] = np.arange(1, n + 1)
        elegidos["scenario_64"] = "confederation_proportional"
        seleccionados.append(elegidos)

    out = pd.concat(seleccionados, ignore_index=True) if seleccionados else candidatos.head(0).copy()
    if len(out) != int(df_reparto["additional_berths"].sum()):
        raise AssertionError("La cantidad seleccionada no coincide con el reparto de cupos.")
    if out["team_name"].duplicated().any():
        raise AssertionError("Una selección fue elegida más de una vez.")
    return out.reset_index(drop=True)


def seleccionar_adicionales_elo_puro(
    df_candidatos: pd.DataFrame,
    n: int = 16,
) -> pd.DataFrame:
    """Selecciona las n mejores no clasificadas del mundo por Elo, sin restricción continental."""
    candidatos = _ordenar_candidatos_por_elo(df_candidatos)
    if len(candidatos) < n:
        raise ValueError(f"Se requieren {n} candidatos y sólo hay {len(candidatos)}.")
    out = candidatos.head(n).copy()
    out["selection_rank_global"] = np.arange(1, n + 1)
    out["scenario_64"] = "elo_pure"
    return out.reset_index(drop=True)


def construir_master_64(
    df_master_48: pd.DataFrame,
    df_adicionales: pd.DataFrame,
    df_ranking_siembra_2025: pd.DataFrame,
    scenario_name: str,
) -> pd.DataFrame:
    """Construye el master de 64 equipos, preservando Elo y ranking de desempate reales."""
    req48 = {"team_name", "confederation", "elo_rating_2026-06-10", "fifa_rank_2026-06-11"}
    reqextra = req48
    reqrank = {"team_name", "fifa_rank_2025-11-19"}
    for nombre, df, req in [
        ("df_master_48", df_master_48, req48),
        ("df_adicionales", df_adicionales, reqextra),
        ("df_ranking_siembra_2025", df_ranking_siembra_2025, reqrank),
    ]:
        faltantes = req - set(df.columns)
        if faltantes:
            raise KeyError(f"{nombre} no contiene {sorted(faltantes)}")

    if len(df_master_48) != 48:
        raise ValueError(f"df_master_48 debe tener 48 filas; tiene {len(df_master_48)}.")
    if len(df_adicionales) != 16:
        raise ValueError(f"df_adicionales debe tener 16 filas; tiene {len(df_adicionales)}.")

    base = df_master_48.copy()
    base["participant_origin"] = "world_cup_2026_original"

    extras = df_adicionales.copy()
    extras["participant_origin"] = "additional_64"

    # Alinea columnas sin inventar valores no disponibles. Las columnas que no
    # corresponden a los equipos adicionales (por ejemplo, grupo real 2026) quedan NA.
    columnas = list(dict.fromkeys(list(base.columns) + list(extras.columns)))
    master = pd.DataFrame.from_records(
        base.to_dict("records") + extras.to_dict("records"),
        columns=columnas,
    )
    master["team_name"] = master["team_name"].astype(str).str.strip()
    if master["team_name"].duplicated().any():
        dups = master.loc[master["team_name"].duplicated(keep=False), "team_name"].tolist()
        raise ValueError(f"Hay equipos duplicados al construir el master 64: {dups}")
    if len(master) != 64:
        raise AssertionError("El master de 64 no contiene exactamente 64 selecciones.")

    ranking = df_ranking_siembra_2025[["team_name", "fifa_rank_2025-11-19"]].copy()
    ranking["team_name"] = ranking["team_name"].astype(str).str.strip()
    if ranking["team_name"].duplicated().any():
        raise ValueError("El ranking de siembra 2025 contiene team_name duplicados.")

    master = master.merge(ranking, on="team_name", how="left", validate="one_to_one")
    if master["fifa_rank_2025-11-19"].isna().any():
        faltan = master.loc[master["fifa_rank_2025-11-19"].isna(), "team_name"].tolist()
        raise ValueError(f"Falta Ranking FIFA 19/11/2025 para: {faltan}")

    master["scenario_64"] = scenario_name
    master["host"] = master["team_name"].isin(HOSTS_2026)

    if master[["elo_rating_2026-06-10", "fifa_rank_2026-06-11"]].isna().any().any():
        raise ValueError("Hay Elo o Ranking FIFA de desempate faltante en el master 64.")
    if master["confederation"].isna().any():
        raise ValueError("Hay confederaciones faltantes en el master 64.")

    return master.sort_values("fifa_rank_2025-11-19").reset_index(drop=True)


def construir_bombos_64(
    df_master_64: pd.DataFrame,
    hosts: Iterable[str] = HOSTS_2026,
) -> pd.DataFrame:
    """
    Construye cuatro bombos de 16 adaptando la lógica del sorteo FIFA 2026.

    - Canadá, México y USA van automáticamente al Bombo 1.
    - Los otros 13 lugares del Bombo 1 son para los mejor rankeados restantes.
    - Bombo 2, 3 y 4 contienen los siguientes bloques de 16 por Ranking FIFA 19/11/2025.
    """
    requeridas = {"team_name", "confederation", "fifa_rank_2025-11-19"}
    faltantes = requeridas - set(df_master_64.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas para construir bombos: {sorted(faltantes)}")
    if len(df_master_64) != 64 or df_master_64["team_name"].nunique() != 64:
        raise ValueError("Se requieren exactamente 64 selecciones únicas para construir bombos.")

    host_list = [str(h).strip() for h in hosts]
    equipos = df_master_64.copy()
    equipos["team_name"] = equipos["team_name"].astype(str).str.strip()
    faltan_hosts = set(host_list) - set(equipos["team_name"])
    if faltan_hosts:
        raise ValueError(f"Faltan anfitriones en el master 64: {sorted(faltan_hosts)}")

    no_hosts = equipos.loc[~equipos["team_name"].isin(host_list)].sort_values(
        ["fifa_rank_2025-11-19", "team_name"], ascending=[True, True], kind="mergesort"
    )
    host_df = equipos.set_index("team_name").loc[host_list].reset_index()

    cortes = {
        1: pd.concat([host_df, no_hosts.iloc[:13]], ignore_index=True),
        2: no_hosts.iloc[13:29].copy(),
        3: no_hosts.iloc[29:45].copy(),
        4: no_hosts.iloc[45:61].copy(),
    }

    filas = []
    for pot, sub in cortes.items():
        if len(sub) != 16:
            raise AssertionError(f"Bombo {pot} no tiene 16 equipos: {len(sub)}")
        for orden, (_, row) in enumerate(sub.iterrows(), start=1):
            filas.append({
                "pot": pot,
                "order_in_pot": orden,
                "team_name": row["team_name"],
                "confederation": row["confederation"],
                "fifa_rank_2025-11-19": int(row["fifa_rank_2025-11-19"]),
                "host": row["team_name"] in host_list,
            })

    out = pd.DataFrame(filas)
    if out["team_name"].nunique() != 64:
        raise AssertionError("Los bombos no contienen 64 equipos únicos.")
    if not set(host_list).issubset(set(out.loc[out["pot"] == 1, "team_name"])):
        raise AssertionError("Los tres anfitriones deben quedar en el Bombo 1.")
    return out


def _compatible_confederacion(
    confed: str,
    confeds_actuales: list[str],
    max_uefa: int = 2,
) -> bool:
    confed = str(confed).upper().strip()
    actuales = [str(c).upper().strip() for c in confeds_actuales]
    if confed == "UEFA":
        return actuales.count("UEFA") < max_uefa
    return confed not in actuales


def validar_sorteo_64(
    detalle_sorteo: pd.DataFrame,
    min_uefa: int = 1,
    max_uefa: int = 2,
) -> None:
    """Valida bombos, slots y restricciones confederativas del sorteo contrafactual."""
    requeridas = {"group", "slot_in_group", "pot", "team_name", "confederation"}
    faltantes = requeridas - set(detalle_sorteo.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas del sorteo: {sorted(faltantes)}")
    if len(detalle_sorteo) != 64 or detalle_sorteo["team_name"].nunique() != 64:
        raise ValueError("El detalle del sorteo debe contener 64 equipos únicos.")
    if detalle_sorteo["group"].nunique() != 16:
        raise ValueError("El sorteo debe contener 16 grupos.")

    for g, sub in detalle_sorteo.groupby("group"):
        if sorted(sub["pot"].astype(int).tolist()) != [1, 2, 3, 4]:
            raise ValueError(f"Grupo {g}: debe contener exactamente un equipo de cada bombo.")
        if sorted(sub["slot_in_group"].astype(int).tolist()) != [1, 2, 3, 4]:
            raise ValueError(f"Grupo {g}: slots inválidos.")
        counts = sub["confederation"].astype(str).str.upper().value_counts()
        for conf, n in counts.items():
            if conf == "UEFA":
                if not (min_uefa <= n <= max_uefa):
                    raise ValueError(f"Grupo {g}: cantidad UEFA inválida ({n}).")
            elif n > 1:
                raise ValueError(f"Grupo {g}: hay {n} selecciones de {conf}.")


def _asignar_bombo_backtracking(
    equipos_pot: list[dict],
    grupos_estado: dict[str, list[dict]],
    rng: np.random.Generator,
    max_uefa: int,
) -> bool:
    """
    Asigna un bombo completo mediante matching bipartito aleatorizado.

    Se conserva el nombre histórico de la función para no romper imports internos,
    pero la implementación usa caminos aumentantes en vez de explorar el árbol
    combinatorio completo. Esto hace viable generar muchos sorteos Monte Carlo.
    """
    pot = int(equipos_pot[0]["pot"])
    target_size_before = pot - 1
    grupos = [g for g in grupos_estado if len(grupos_estado[g]) == target_size_before]
    if len(grupos) != len(equipos_pot):
        return False

    equipos = list(equipos_pot)
    # Orden aleatorio de equipos y de preferencias para conservar variabilidad del sorteo.
    orden_equipos = [int(i) for i in rng.permutation(len(equipos))]
    preferencias: dict[int, list[str]] = {}
    for i, team in enumerate(equipos):
        compatibles = []
        for g in grupos:
            confs = [x["confederation"] for x in grupos_estado[g]]
            if _compatible_confederacion(team["confederation"], confs, max_uefa):
                compatibles.append(g)
        if not compatibles:
            return False
        perm = rng.permutation(len(compatibles))
        preferencias[i] = [compatibles[int(j)] for j in perm]

    # match_grupo[g] = índice del equipo asignado.
    match_grupo: dict[str, int] = {}

    def aumentar(i_equipo: int, vistos: set[str]) -> bool:
        for g in preferencias[i_equipo]:
            if g in vistos:
                continue
            vistos.add(g)
            if g not in match_grupo or aumentar(match_grupo[g], vistos):
                match_grupo[g] = i_equipo
                return True
        return False

    for i in orden_equipos:
        if not aumentar(i, set()):
            return False

    if len(match_grupo) != len(grupos):
        return False

    for g, i in match_grupo.items():
        grupos_estado[g].append(equipos[i])
    return True




def _generar_sorteo_valido_inicial_64(
    df_bombos: pd.DataFrame,
    rng: np.random.Generator,
    group_labels: Iterable[str] | None = None,
    min_uefa: int = 1,
    max_uefa: int = 2,
    max_attempts: int = 500,
) -> tuple[dict[str, list[str]], pd.DataFrame]:
    """Genera un sorteo válido y reproducible de 16 grupos para el formato 64.

    Procedimiento de muestreo:
    - permuta aleatoriamente el Bombo 1 sobre los 16 grupos;
    - asigna los Bombos 2-4 mediante matching bipartito aleatorizado bajo las
      restricciones confederativas;
    - una vez definida la composición, mantiene Bombo 1 en slot 1 y permuta
      aleatoriamente Bombos 2-4 entre slots 2-4.

    No existe un procedimiento FIFA oficial para 64 equipos. Este generador es
    una decisión contrafactual reproducible e induce su propia distribución
    sobre sorteos válidos; NO se afirma que sea uniforme.
    """
    if rng is None:
        raise ValueError("Se requiere un np.random.Generator para el sorteo.")
    requeridas = {"pot", "team_name", "confederation", "fifa_rank_2025-11-19", "host"}
    faltantes = requeridas - set(df_bombos.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de bombos: {sorted(faltantes)}")

    labels = list(group_labels) if group_labels is not None else [
        chr(ord("A") + i) for i in range(16)
    ]
    if len(labels) != 16 or len(set(labels)) != 16:
        raise ValueError("group_labels debe contener exactamente 16 etiquetas únicas.")

    for pot in (1, 2, 3, 4):
        if len(df_bombos.loc[df_bombos["pot"] == pot]) != 16:
            raise ValueError(f"El bombo {pot} debe contener exactamente 16 equipos.")

    records_by_pot: dict[int, list[dict]] = {}
    for pot in (1, 2, 3, 4):
        records_by_pot[pot] = df_bombos.loc[
            df_bombos["pot"] == pot
        ].to_dict("records")
        for r in records_by_pot[pot]:
            r["pot"] = pot

    for _attempt in range(max_attempts):
        estado: dict[str, list[dict]] = {g: [] for g in labels}

        p1 = [records_by_pot[1][i] for i in rng.permutation(16)]
        for g, team in zip(labels, p1):
            estado[g].append(team)

        success = True
        for pot in (2, 3, 4):
            if not _asignar_bombo_backtracking(
                records_by_pot[pot], estado, rng, max_uefa
            ):
                success = False
                break
        if not success:
            continue

        if any(
            sum(str(x["confederation"]).upper() == "UEFA" for x in teams)
            < min_uefa
            for teams in estado.values()
        ):
            continue

        filas = []
        for g in labels:
            por_pot = {int(x["pot"]): x for x in estado[g]}
            slot_por_pot = {1: 1}
            perm_slots = [2, 3, 4]
            perm_slots = [perm_slots[i] for i in rng.permutation(3)]
            for pot, slot in zip((2, 3, 4), perm_slots):
                slot_por_pot[pot] = slot

            for pot in (1, 2, 3, 4):
                x = por_pot[pot]
                filas.append({
                    "group": g,
                    "slot_in_group": slot_por_pot[pot],
                    "pot": pot,
                    "team_name": x["team_name"],
                    "confederation": x["confederation"],
                    "fifa_rank_2025-11-19": int(x["fifa_rank_2025-11-19"]),
                    "host": bool(x["host"]),
                })

        detalle = pd.DataFrame(filas).sort_values(
            ["group", "slot_in_group"]
        ).reset_index(drop=True)
        validar_sorteo_64(
            detalle, min_uefa=min_uefa, max_uefa=max_uefa
        )
        grupos = construir_grupos_desde_dataframe(detalle)
        return grupos, detalle

    raise RuntimeError(
        f"No se pudo generar un sorteo 64 válido en {max_attempts} intentos."
    )


def _grupo_valido_asignacion_64(asignacion: dict[tuple[int, str], dict], group: str) -> bool:
    confs = [
        str(asignacion[(pot, group)]["confederation"]).upper().strip()
        for pot in (1, 2, 3, 4)
    ]
    uefa = sum(c == "UEFA" for c in confs)
    if not (1 <= uefa <= 2):
        return False
    non_uefa = [c for c in confs if c != "UEFA"]
    return len(non_uefa) == len(set(non_uefa))


def _uniformizar_sorteo_64_mcmc(
    detalle_inicial: pd.DataFrame,
    rng: np.random.Generator,
    n_steps: int,
) -> tuple[pd.DataFrame, dict]:
    """Aproxima una distribución uniforme sobre composiciones 64 válidas.

    El kernel usa movimientos simétricos dentro de los bombos. Al aceptar toda
    propuesta que conserva las restricciones y rechazar el resto, la uniforme
    es distribución estacionaria sobre el espacio conectado de sorteos válidos.
    """
    if n_steps <= 0:
        raise ValueError("n_steps debe ser positivo para uniformizar el sorteo 64.")

    groups = sorted(detalle_inicial["group"].astype(str).unique().tolist())
    if len(groups) != 16:
        raise ValueError("Se esperaban 16 grupos para uniformizar el formato 64.")
    asignacion = {}
    for row in detalle_inicial.to_dict("records"):
        asignacion[(int(row["pot"]), str(row["group"]))] = dict(row)

    accepted = 0

    def proposal_ok(affected: set[str]) -> bool:
        return all(_grupo_valido_asignacion_64(asignacion, g) for g in affected)

    for _ in range(int(n_steps)):
        if float(rng.random()) < 0.82:
            pot = int(rng.integers(1, 5))
            k = int(rng.choice(np.array([2, 3, 4]), p=np.array([0.62, 0.28, 0.10])))
            chosen = [groups[int(i)] for i in rng.choice(len(groups), size=k, replace=False)]
            old = [asignacion[(pot, g)] for g in chosen]
            direction = 1 if k == 2 or float(rng.random()) < 0.5 else -1
            new = old[-direction:] + old[:-direction] if direction == 1 else old[1:] + old[:1]
            for g, rec in zip(chosen, new):
                asignacion[(pot, g)] = rec
            if proposal_ok(set(chosen)):
                accepted += 1
            else:
                for g, rec in zip(chosen, old):
                    asignacion[(pot, g)] = rec
        else:
            pots = [int(x) for x in rng.choice(np.array([1, 2, 3, 4]), size=2, replace=False)]
            chosen = [groups[int(i)] for i in rng.choice(len(groups), size=2, replace=False)]
            g1, g2 = chosen
            old = {(p, g): asignacion[(p, g)] for p in pots for g in chosen}
            for p in pots:
                asignacion[(p, g1)], asignacion[(p, g2)] = asignacion[(p, g2)], asignacion[(p, g1)]
            if proposal_ok(set(chosen)):
                accepted += 1
            else:
                for key, rec in old.items():
                    asignacion[key] = rec

    filas = []
    for g in groups:
        slot_por_pot = {1: 1}
        perm_slots = [2, 3, 4]
        perm_slots = [perm_slots[int(i)] for i in rng.permutation(3)]
        for pot, slot in zip((2, 3, 4), perm_slots):
            slot_por_pot[pot] = slot
        for pot in (1, 2, 3, 4):
            x = asignacion[(pot, g)]
            filas.append({
                "group": g,
                "slot_in_group": slot_por_pot[pot],
                "pot": pot,
                "team_name": x["team_name"],
                "confederation": x["confederation"],
                "fifa_rank_2025-11-19": int(x["fifa_rank_2025-11-19"]),
                "host": bool(x["host"]),
            })
    detalle = pd.DataFrame(filas).sort_values(
        ["group", "slot_in_group"], kind="mergesort"
    ).reset_index(drop=True)
    validar_sorteo_64(detalle)
    diagnostics = {
        "sampler": "mcmc_uniform_target",
        "mcmc_steps": int(n_steps),
        "mcmc_accepted": int(accepted),
        "mcmc_acceptance_rate": float(accepted / n_steps),
    }
    detalle.attrs.update(diagnostics)
    return detalle, diagnostics


def sortear_grupos_64(
    df_bombos: pd.DataFrame,
    rng: np.random.Generator,
    group_labels: Iterable[str] | None = None,
    min_uefa: int = 1,
    max_uefa: int = 2,
    max_attempts: int = 500,
    uniform_steps: int = 5000,
) -> tuple[dict[str, list[str]], pd.DataFrame]:
    """Genera un sorteo 64 con objetivo uniforme sobre composiciones válidas.

    El formato 64 no tiene mecanismo FIFA oficial. Se genera primero un estado
    válido y luego se aplica el mismo principio MCMC uniforme usado para 48.
    """
    grupos0, detalle0 = _generar_sorteo_valido_inicial_64(
        df_bombos,
        rng,
        group_labels=group_labels,
        min_uefa=min_uefa,
        max_uefa=max_uefa,
        max_attempts=max_attempts,
    )
    detalle, diagnostics = _uniformizar_sorteo_64_mcmc(
        detalle0, rng, n_steps=uniform_steps
    )
    grupos = construir_grupos_desde_dataframe(detalle)
    return grupos, detalle


def generar_sorteos_64(
    df_bombos: pd.DataFrame,
    n_sorteos: int,
    seed: int,
    min_uefa: int = 1,
    max_uefa: int = 2,
    uniform_steps: int = 5000,
) -> list[dict]:
    """Genera múltiples sorteos válidos e independientes a partir de una seed raíz."""
    if not isinstance(n_sorteos, (int, np.integer)) or n_sorteos <= 0:
        raise ValueError("n_sorteos debe ser un entero positivo.")
    root_rng = np.random.default_rng(seed)
    salidas = []
    for i in range(1, n_sorteos + 1):
        seed_sorteo = int(root_rng.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32))
        grupos, detalle = sortear_grupos_64(
            df_bombos,
            np.random.default_rng(seed_sorteo),
            min_uefa=min_uefa,
            max_uefa=max_uefa,
            uniform_steps=uniform_steps,
        )
        salidas.append({
            "sorteo_id": i,
            "seed_sorteo": seed_sorteo,
            "grupos": grupos,
            "detalle": detalle,
            "sampler": detalle.attrs.get("sampler"),
            "mcmc_steps": detalle.attrs.get("mcmc_steps"),
            "mcmc_acceptance_rate": detalle.attrs.get("mcmc_acceptance_rate"),
        })
    return salidas


def reconstruir_formato_48_desde_resultados_reales(
    grupos: dict[str, list[str]],
    df_resultados: pd.DataFrame,
    df_master_teams: pd.DataFrame,
    bloques_cierre: list[list[str]] | None = None,
) -> dict:
    """
    Reconstruye tablas del Mundial 2026 usando los 72 marcadores observados.

    Se usa sólo como validación descriptiva/estructural; no calibra el modelo probabilístico.
    """
    requeridas = {"group", "matchday", "team_a", "team_b", "goals_a", "goals_b"}
    faltantes = requeridas - set(df_resultados.columns)
    if faltantes:
        raise KeyError(f"Faltan columnas de resultados reales: {sorted(faltantes)}")
    validar_estructura_grupos(grupos, 12, 48)

    resultados_grupos: dict[str, dict] = {}
    for g, equipos in grupos.items():
        sub = df_resultados.loc[df_resultados["group"].astype(str) == str(g)].copy()
        if len(sub) != 6:
            raise ValueError(f"Grupo {g}: se esperaban 6 resultados reales y hay {len(sub)}.")
        fijos = [
            {
                "jornada": int(r.matchday),
                "equipo_a": r.team_a,
                "equipo_b": r.team_b,
                "goles_a": int(r.goals_a),
                "goles_b": int(r.goals_b),
            }
            for r in sub.itertuples(index=False)
        ]
        resultados_grupos[g] = simular_grupo(
            equipos,
            resultados_fijos=fijos,
            df_master_teams=df_master_teams,
        )

    clasificados, terceros = clasificar_formato_48(resultados_grupos, df_master_teams)
    out = {
        "formato": 48,
        "modo": "resultados_reales",
        "resultados_grupos": resultados_grupos,
        "tabla_terceros": terceros,
        "clasificados_32": clasificados,
    }
    if bloques_cierre is not None:
        out["contextos_jornada3"] = construir_contextos_jornada3_48(
            resultados_grupos, bloques_cierre, df_master_teams
        )
    return out


