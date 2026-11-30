#!/usr/bin/env python3
"""Benchmark reproducible del rejection sampling para el redraw 48.

Estima la tasa de aceptación del rechazo completo bajo las mismas restricciones
estructurales usadas por el redraw de 48:
- cuatro bombos reales de 12;
- México=A1, Canadá=B1 y USA=D1;
- restricciones confederativas de las entradas del sorteo, incluidos play-offs;
- 1--2 UEFA por grupo;
- Spain/Argentina y France/England en pathways opuestos.

Cada propuesta se genera uniformemente dentro de los bombos, condicionada sólo
a las posiciones fijas de los anfitriones. La validación se hace por etapas para
ahorrar cómputo; dejar de generar los bombos restantes una vez rechazada una
propuesta no cambia la distribución ni el conteo del rejection sampler.

Uso:
    python scripts/benchmark_rejection_sampling_48.py
"""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd


CONF_BITS = {
    "AFC": 1 << 0,
    "CAF": 1 << 1,
    "CONCACAF": 1 << 2,
    "CONMEBOL": 1 << 3,
    "OFC": 1 << 4,
}
GROUP_LABELS = list("ABCDEFGHIJKL")
GROUP_INDEX = {g: i for i, g in enumerate(GROUP_LABELS)}
HOST_GROUPS = {"Mexico": "A", "Canada": "B", "USA": "D"}
FREE_POT1_GROUPS = np.array(
    [GROUP_INDEX[g] for g in GROUP_LABELS if g not in HOST_GROUPS.values()],
    dtype=np.int8,
)
PATHWAY_1 = frozenset({"D", "E", "F", "G", "H", "I"})
PATHWAY_1_MASK = np.array([g in PATHWAY_1 for g in GROUP_LABELS], dtype=bool)


def constraint_confederations(draw_entry: str, confederation: str) -> tuple[str, ...]:
    entry = str(draw_entry).strip()
    conf = str(confederation).upper().strip()
    if entry.startswith("UEFA Play-Off"):
        return ("UEFA",)
    if entry == "FIFA Play-Off 1":
        return ("CAF", "CONCACAF", "OFC")
    if entry == "FIFA Play-Off 2":
        return ("AFC", "CONCACAF", "CONMEBOL")
    return (conf,)


def encode_record(draw_entry: str, confederation: str) -> tuple[np.uint8, np.uint8]:
    confs = constraint_confederations(draw_entry, confederation)
    mask = 0
    for conf in confs:
        if conf != "UEFA":
            mask |= CONF_BITS[conf]
    return np.uint8(mask), np.uint8(int("UEFA" in confs))


def encode_pot(df: pd.DataFrame, pot: int) -> tuple[np.ndarray, np.ndarray, list[str]]:
    sub = df.loc[df["draw_pot_2026"].astype(int) == pot].copy()
    if len(sub) != 12:
        raise ValueError(f"El bombo {pot} debe tener 12 entradas; tiene {len(sub)}.")
    masks, uefas = [], []
    for row in sub.itertuples(index=False):
        m, u = encode_record(row.draw_entry_2026, row.confederation)
        masks.append(m)
        uefas.append(u)
    return (
        np.array(masks, dtype=np.uint8),
        np.array(uefas, dtype=np.uint8),
        sub["team_name"].astype(str).tolist(),
    )


def partial_valid(
    masks_list: list[np.ndarray],
    uefas_list: list[np.ndarray],
    *,
    final: bool,
) -> np.ndarray:
    n = masks_list[0].shape[0]
    valid = np.ones(n, dtype=bool)

    for i in range(len(masks_list)):
        for j in range(i):
            valid &= ~np.any((masks_list[i] & masks_list[j]) != 0, axis=1)

    uefa_count = sum(uefas_list)
    valid &= ~np.any(uefa_count > 2, axis=1)
    if final:
        valid &= ~np.any(uefa_count < 1, axis=1)
    return valid


def benchmark(master_csv: Path, proposals: int, seed: int, batch_size: int) -> dict:
    df = pd.read_csv(master_csv, encoding="utf-8-sig")
    required = {"team_name", "confederation", "draw_pot_2026", "draw_entry_2026"}
    missing = required - set(df.columns)
    if missing:
        raise KeyError(f"Faltan columnas: {sorted(missing)}")

    p1_mask_all, p1_uefa_all, p1_names_all = encode_pot(df, 1)
    p2_mask, p2_uefa, _ = encode_pot(df, 2)
    p3_mask, p3_uefa, _ = encode_pot(df, 3)
    p4_mask, p4_uefa, _ = encode_pot(df, 4)

    name_to_p1 = {name: i for i, name in enumerate(p1_names_all)}
    for host in HOST_GROUPS:
        if host not in name_to_p1:
            raise ValueError(f"Falta anfitrión {host} en el Bombo 1.")

    free_idx = [i for i, name in enumerate(p1_names_all) if name not in HOST_GROUPS]
    p1_names = np.array([p1_names_all[i] for i in free_idx], dtype=object)
    p1_mask = p1_mask_all[free_idx]
    p1_uefa = p1_uefa_all[free_idx]
    if len(p1_names) != 9:
        raise AssertionError("Deben quedar 9 equipos móviles en el Bombo 1.")

    special = {
        name: int(np.where(p1_names == name)[0][0])
        for name in ("Spain", "Argentina", "France", "England")
    }

    rng = np.random.default_rng(seed)
    stage_counts = {
        "after_pathways": 0,
        "after_pot2": 0,
        "after_pot3": 0,
        "valid_complete": 0,
    }

    start = time.perf_counter()
    done = 0

    while done < proposals:
        b = min(batch_size, proposals - done)

        base1 = np.broadcast_to(np.arange(9, dtype=np.int8), (b, 9))
        perm1 = rng.permuted(base1, axis=1)
        inv = np.empty_like(perm1)
        rows = np.arange(b)[:, None]
        inv[rows, perm1] = np.arange(9, dtype=np.int8)

        g_spain = FREE_POT1_GROUPS[inv[:, special["Spain"]]]
        g_arg = FREE_POT1_GROUPS[inv[:, special["Argentina"]]]
        g_france = FREE_POT1_GROUPS[inv[:, special["France"]]]
        g_england = FREE_POT1_GROUPS[inv[:, special["England"]]]

        keep1 = (
            (PATHWAY_1_MASK[g_spain] != PATHWAY_1_MASK[g_arg])
            & (PATHWAY_1_MASK[g_france] != PATHWAY_1_MASK[g_england])
        )
        stage_counts["after_pathways"] += int(keep1.sum())
        if not keep1.any():
            done += b
            continue

        perm1 = perm1[keep1]
        n1 = len(perm1)
        m1 = np.zeros((n1, 12), dtype=np.uint8)
        u1 = np.zeros((n1, 12), dtype=np.uint8)

        for host, group in HOST_GROUPS.items():
            idx = name_to_p1[host]
            g = GROUP_INDEX[group]
            m1[:, g] = p1_mask_all[idx]
            u1[:, g] = p1_uefa_all[idx]

        for col, g in enumerate(FREE_POT1_GROUPS):
            idx = perm1[:, col]
            m1[:, g] = p1_mask[idx]
            u1[:, g] = p1_uefa[idx]

        base2 = np.broadcast_to(np.arange(12, dtype=np.int8), (n1, 12))
        perm2 = rng.permuted(base2, axis=1)
        m2, u2 = p2_mask[perm2], p2_uefa[perm2]
        keep2 = partial_valid([m1, m2], [u1, u2], final=False)
        stage_counts["after_pot2"] += int(keep2.sum())
        if not keep2.any():
            done += b
            continue

        m1, u1, m2, u2 = m1[keep2], u1[keep2], m2[keep2], u2[keep2]
        n2 = len(m1)

        base3 = np.broadcast_to(np.arange(12, dtype=np.int8), (n2, 12))
        perm3 = rng.permuted(base3, axis=1)
        m3, u3 = p3_mask[perm3], p3_uefa[perm3]
        keep3 = partial_valid([m1, m2, m3], [u1, u2, u3], final=False)
        stage_counts["after_pot3"] += int(keep3.sum())
        if not keep3.any():
            done += b
            continue

        m1, u1 = m1[keep3], u1[keep3]
        m2, u2 = m2[keep3], u2[keep3]
        m3, u3 = m3[keep3], u3[keep3]
        n3 = len(m1)

        base4 = np.broadcast_to(np.arange(12, dtype=np.int8), (n3, 12))
        perm4 = rng.permuted(base4, axis=1)
        m4, u4 = p4_mask[perm4], p4_uefa[perm4]
        keep4 = partial_valid([m1, m2, m3, m4], [u1, u2, u3, u4], final=True)
        stage_counts["valid_complete"] += int(keep4.sum())
        done += b

    elapsed = time.perf_counter() - start
    valid = stage_counts["valid_complete"]

    return {
        "benchmark": "48-team full rejection sampling acceptance diagnostic",
        "proposals": int(proposals),
        "seed": int(seed),
        "batch_size": int(batch_size),
        "valid_draws": int(valid),
        "acceptance_rate": float(valid / proposals),
        "acceptance_percent": float(100 * valid / proposals),
        "proposals_per_valid_point_estimate": float(proposals / valid) if valid else None,
        "stage_counts": stage_counts,
        "elapsed_seconds_vectorized_diagnostic": float(elapsed),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "notes": [
            "Elapsed time belongs to the vectorized diagnostic implementation and must not be used as the runtime of the original Python rejection sampler.",
            "The acceptance-rate estimate is noisy because valid draws are extremely rare; its purpose is to document computational impracticality, not to estimate the rate with high precision.",
            "The sampler conditions only on fixed host positions and pot membership before rejection; all remaining restrictions are checked by rejection.",
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--proposals", type=int, default=20_000_000)
    parser.add_argument("--seed", type=int, default=20_261_028)
    parser.add_argument("--batch-size", type=int, default=1_000_000)
    parser.add_argument(
        "--master-csv",
        type=Path,
        default=Path("Datos/processed/equipos_master_tesis.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("Resultados/auditoria_convergencia/rejection_sampling_48_benchmark.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.proposals <= 0 or args.batch_size <= 0:
        raise ValueError("proposals y batch-size deben ser positivos.")

    result = benchmark(args.master_csv, args.proposals, args.seed, args.batch_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

