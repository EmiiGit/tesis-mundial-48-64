"""
src/modelo_partido.py
---------------------
Módulo reutilizable del modelo probabilístico de partidos para la tesis
"Mundial 48 vs 64 equipos".

Implementación canónica según la metodología de Csató y Gyimesi (2026) / Football Rankings (2020):
- Win expectancy Elo
- Calibración polinómica de goles esperados lambda (general, home y away)
- Simulación de marcadores Poisson
- Simulación completa de un partido entre dos selecciones
"""

from pathlib import Path
import numpy as np
import pandas as pd

# Conjunto de anfitriones oficiales del Mundial 2026
HOSTS_SET = {"Canada", "Mexico", "USA"}

# Única especificación del Mundial 2026: +100 Elo cuando participa exactamente
# un anfitrión; calibraciones home/away. Ningún ajuste entre dos anfitriones.
DEFAULT_HOST_ADVANTAGE_ELO = 100.0
HOST_ADVANTAGE_ELO_CSATO = 100.0

# Alias retrocompatible para notebooks/código histórico. No controla el valor
# por defecto del modelo: las funciones usan DEFAULT_HOST_ADVANTAGE_ELO.
HOST_ADVANTAGE_ELO = HOST_ADVANTAGE_ELO_CSATO


def validar_ventaja_anfitrion(valor: float) -> None:
    """Evita ejecutar accidentalmente una especificación descartada."""
    if not np.isfinite(valor) or float(valor) != 100.0:
        raise ValueError("El modelo Mundial 2026 requiere host_advantage_elo=100.")


def elos_efectivos(equipo_a, equipo_b, elo_a, elo_b, host_advantage_elo=100.0):
    """Ajuste simétrico único, compartido por partido, incentivos y paridad."""
    validar_ventaja_anfitrion(host_advantage_elo)
    a, b = float(elo_a), float(elo_b)
    ha, hb = equipo_a in HOSTS_SET, equipo_b in HOSTS_SET
    if ha and not hb:
        a += 100.0
    elif hb and not ha:
        b += 100.0
    return a, b


def elo_expected_score(elo_a: float, elo_b: float) -> float:
    """
    Calcula la win expectancy W_ij del equipo A frente al equipo B
    a partir de sus ratings Elo mediante la función logística estándar.
    """
    delta_elo = float(elo_a) - float(elo_b)
    return 1.0 / (1.0 + 10.0 ** (-delta_elo / 400.0))


def obtener_elo(
    nombre_equipo: str,
    df_master_teams: pd.DataFrame
) -> float:
    """
    Obtiene el rating Elo de una selección desde el dataset maestro.
    """
    if "team_name" not in df_master_teams.columns or "elo_rating_2026-06-10" not in df_master_teams.columns:
        raise KeyError("El DataFrame maestro debe contener las columnas 'team_name' y 'elo_rating_2026-06-10'.")

    filtro = (
        df_master_teams["team_name"].str.strip().str.lower()
        == nombre_equipo.strip().lower()
    )

    coincidencias = df_master_teams[filtro]

    if len(coincidencias) == 0:
        raise ValueError(
            f"La selección '{nombre_equipo}' no fue encontrada en df_master_teams."
        )

    if len(coincidencias) > 1:
        raise ValueError(
            f"Se encontraron múltiples coincidencias para '{nombre_equipo}' en df_master_teams."
        )

    val = coincidencias.iloc[0]["elo_rating_2026-06-10"]
    if pd.isna(val):
        raise ValueError(f"El rating Elo para la selección '{nombre_equipo}' es nulo.")

    return float(val)


def expected_goals_general(w: float) -> float:
    """
    Calcula lambda cuando ninguno de los dos equipos tiene ventaja de anfitrión
    a partir de su win expectancy W, siguiendo la calibración de
    Csató y Gyimesi (2026) / Football Rankings (2020).
    """
    w_val = float(w)
    if not (0.0 < w_val < 1.0):
        raise ValueError(
            f"El valor de win expectancy W debe estar estrictamente en el intervalo (0, 1). Valor recibido: {w}"
        )

    if w_val <= 0.9:
        lam = (
            3.90388 * (w_val ** 4)
            - 0.58486 * (w_val ** 3)
            - 2.98315 * (w_val ** 2)
            + 3.13160 * w_val
            + 0.33193
        )
    else:
        dw = w_val - 0.9
        lam = (
            308097.45501 * (dw ** 4)
            - 42803.04696 * (dw ** 3)
            + 2116.35304 * (dw ** 2)
            - 9.61869 * dw
            + 2.86899
        )

    return float(lam)


def expected_goals_home(w: float) -> float:
    """
    Calcula los goles esperados lambda_home para un equipo anfitrión a partir de su win expectancy W_host,
    siguiendo la calibración empírica de Csató y Gyimesi (2026) / Football Rankings (2020).
    """
    w_val = float(w)
    if not (0.0 < w_val < 1.0):
        raise ValueError(f"El valor de win expectancy W debe estar estrictamente en el intervalo (0, 1). Valor recibido: {w}")

    if w_val <= 0.9:
        lam = (
            -5.42301 * (w_val ** 4)
            + 15.49728 * (w_val ** 3)
            - 12.6499 * (w_val ** 2)
            + 5.36198 * w_val
            + 0.22863
        )
    else:
        dw = w_val - 0.9
        lam = (
            231098.16153 * (dw ** 4)
            - 30953.10199 * (dw ** 3)
            + 1347.51495 * (dw ** 2)
            - 1.63074 * dw
            + 2.54747
        )

    return float(lam)


def expected_goals_away(w_host: float) -> float:
    """
    Calcula los goles esperados lambda_away para la selección visitante que enfrenta al anfitrión
    a partir de la win expectancy DEL ANFITRIÓN W_host,
    siguiendo la calibración empírica de Csató y Gyimesi (2026) / Football Rankings (2020).
    """
    w_val = float(w_host)
    if not (0.0 < w_val < 1.0):
        raise ValueError(f"El valor de win expectancy W_host debe estar estrictamente en el intervalo (0, 1). Valor recibido: {w_host}")

    if w_val < 0.1:
        dw = w_val - 0.1
        lam = (
            90173.57949 * (dw ** 4)
            + 10064.38612 * (dw ** 3)
            + 218.6628 * (dw ** 2)
            - 11.06198 * dw
            + 2.28291
        )
    else:
        lam = (
            -1.25010 * (w_val ** 4)
            - 1.99984 * (w_val ** 3)
            + 6.54946 * (w_val ** 2)
            - 5.83979 * w_val
            + 2.80352
        )

    return float(lam)


def simular_goles_poisson(lambda_goles: float, rng: np.random.Generator) -> int:
    """
    Genera la cantidad discreta de goles convertidos por un equipo a partir del parámetro
    de goles esperados lambda utilizando una distribución de Poisson.
    """
    if lambda_goles < 0:
        raise ValueError(f"El parámetro lambda debe ser no negativo. Valor recibido: {lambda_goles}")
    return int(rng.poisson(lambda_goles))


def simular_marcador_desde_lambdas(
    lambda_a: float,
    lambda_b: float,
    rng: np.random.Generator
) -> tuple[int, int]:
    """
    Simula la cantidad de goles convertidos por la Selección A y la Selección B
    a partir de sus respectivos parámetros lambda.
    """
    goles_a = simular_goles_poisson(lambda_a, rng)
    goles_b = simular_goles_poisson(lambda_b, rng)
    return goles_a, goles_b


def calcular_lambdas_partido(
    equipo_a: str,
    equipo_b: str,
    df_master_teams: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> tuple[float, float]:
    """
    Calcula los goles esperados (lambda_A, lambda_B).

    Con host_advantage_elo=100 (escenario principal), si participa exactamente
    un anfitrión se suma esa ventaja a su Elo y se usan las calibraciones
    home/away.

    Entre dos anfitriones, o entre dos no anfitriones, se utiliza la calibración
    general sin ajuste Elo. Sólo se admite la especificación host_advantage_elo=100.
    """
    host_advantage_elo = float(host_advantage_elo)
    validar_ventaja_anfitrion(host_advantage_elo)

    is_host_a = equipo_a in HOSTS_SET
    is_host_b = equipo_b in HOSTS_SET

    elo_a = obtener_elo(equipo_a, df_master_teams)
    elo_b = obtener_elo(equipo_b, df_master_teams)

    usar_localia_a = host_advantage_elo > 0 and is_host_a and not is_host_b
    usar_localia_b = host_advantage_elo > 0 and is_host_b and not is_host_a

    if usar_localia_a:
        elo_a_adj = elo_a + host_advantage_elo
        w_host = elo_expected_score(elo_a_adj, elo_b)
        lambda_a = expected_goals_home(w_host)
        lambda_b = expected_goals_away(w_host)
    elif usar_localia_b:
        elo_b_adj = elo_b + host_advantage_elo
        w_host = elo_expected_score(elo_b_adj, elo_a)
        lambda_b = expected_goals_home(w_host)
        lambda_a = expected_goals_away(w_host)
    else:
        w_a = elo_expected_score(elo_a, elo_b)
        w_b = elo_expected_score(elo_b, elo_a)
        lambda_a = expected_goals_general(w_a)
        lambda_b = expected_goals_general(w_b)

    return lambda_a, lambda_b


def simular_partido(
    equipo_a: str,
    equipo_b: str,
    rng: np.random.Generator,
    df_master_teams: pd.DataFrame,
    host_advantage_elo: float = DEFAULT_HOST_ADVANTAGE_ELO,
) -> dict:
    """Simula un partido completo bajo el tratamiento de localía elegido."""
    host_advantage_elo = float(host_advantage_elo)
    lambda_a, lambda_b = calcular_lambdas_partido(
        equipo_a,
        equipo_b,
        df_master_teams,
        host_advantage_elo=host_advantage_elo,
    )
    goles_a, goles_b = simular_marcador_desde_lambdas(lambda_a, lambda_b, rng)

    is_host_a = equipo_a in HOSTS_SET
    is_host_b = equipo_b in HOSTS_SET
    if host_advantage_elo > 0 and is_host_a and not is_host_b:
        condicion = f"Anfitrión ({equipo_a}); +{host_advantage_elo:g} Elo"
    elif host_advantage_elo > 0 and is_host_b and not is_host_a:
        condicion = f"Anfitrión ({equipo_b}); +{host_advantage_elo:g} Elo"
    else:
        condicion = "Sin ventaja individual de anfitrión"

    return {
        "equipo_a": equipo_a,
        "equipo_b": equipo_b,
        "goles_a": goles_a,
        "goles_b": goles_b,
        "lambda_a": float(lambda_a),
        "lambda_b": float(lambda_b),
        "condicion": condicion,
        "host_advantage_elo": host_advantage_elo,
    }

