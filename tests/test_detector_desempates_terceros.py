"""Regresiones puntuales de desempates antes de J3 (N04/N05).

Prueban que el detector usa la DG de terceros YA finalizados cuando es
concluyente, sin asignar un marcador ficticio a encuentros futuros.
"""
from src.detector_estados import evaluate_group


def test_terceros_empatados_en_puntos_se_resuelven_por_diferencia_de_gol():
    # Fixture: A-B 3:0; C-D 1:0; A-C 1:0; B-D 3:0.
    # Si ambos partidos J3 empatan, A termina 1.º, B 2.º y C 3.º:
    # C tiene cuatro puntos y DG 0; B también cuatro pero mayor GF.
    previos = ((3, 0), (1, 0), (1, 0), (3, 0))
    ranking = (1, 2, 3, 4)
    tercero_mejor = (4, 1, 5, -20)
    tercero_peor = (4, -1, 5, -20)

    # Los otros 11 grupos YA terminaron. Los puestos 8.º y 9.º
    # se deciden por DG, no por puntos.
    clasifica = evaluate_group(
        previos, ranking, 48,
        known_thirds=(tercero_mejor,) * 7 + (tercero_peor,) * 4,
        pending_bounds=(),
    )
    eliminado = evaluate_group(
        previos, ranking, 48,
        known_thirds=(tercero_mejor,) * 8 + (tercero_peor,) * 3,
        pending_bounds=(),
    )

    # Escenario 4 (índice desde cero): empate y empate. Equipo C: índice 2.
    assert clasifica["q"][4, 2]
    assert not clasifica["e"][4, 2]
    assert eliminado["e"][4, 2]
    assert not eliminado["q"][4, 2]


def test_diferencia_de_gol_actual_no_fija_un_marcador_futuro():
    # Con el mismo historial, C queda tercero con tres puntos si
    # A-D empata y C pierde contra B. No sabemos por cuánto pierde C.
    previos = ((3, 0), (1, 0), (1, 0), (3, 0))
    ranking = (1, 2, 3, 4)
    superiores = (3, 0, 5, -20)
    inferiores = (3, -5, 5, -20)
    resultado = evaluate_group(
        previos, ranking, 48,
        known_thirds=(superiores,) * 7 + (inferiores,) * 4,
        pending_bounds=(),
    )

    # Escenario 3: A-D empate; B vence a C.
    # C podría perder por un gol (y superar a cuatro terceros por DG)
    # o por una goleada (y quedar por debajo). No se certifica nada.
    assert not resultado["q"][3, 2]
    assert not resultado["e"][3, 2]
