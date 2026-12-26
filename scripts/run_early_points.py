"""Added after the results of run_memory_dial.py: the two real rules again, with the points given at the moment
they are decided instead of at the end of the piece. Same memory, same best behaviour, same learner; only the
timing of the points changes. Writes results/memory_dial/early_points.json.

    python -I scripts/run_early_points.py
"""
from __future__ import annotations

import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_memory_dial as memory  # noqa: E402
import numpy as np  # noqa: E402
from markov_music.memory_practice import RHYTHM, MemoryLearner  # noqa: E402


def one_run(job):
    index, repeat = job
    what, world, strength, best, use_memory = memory.RULES[index]
    learner = MemoryLearner(world, strength, use_memory=use_memory, early=True,
                            max_states=8_000_000 if world.kind == RHYTHM and use_memory else 4_000_000)
    rng, play_rng = (np.random.default_rng([memory.SEED + 1, index, repeat, k]) for k in (0, 1))
    rates, bits, done = [], [], 0
    for pieces in memory.CHECKS:
        if not learner.practise_random(pieces - done, rng):
            break
        done = pieces
        rate, moved = learner.measure(memory.PLAYED, play_rng)
        rates.append(rate)
        bits.append((best - (strength * rate - moved)) / math.log(2))
        line = memory.dial.first_held(rates)
        if line is not None:
            return index, {"line": memory.CHECKS[line], "rate at line": rates[line], "bits at line": bits[line], "rates": rates}
    return index, {"line": None, "pieces made": done, "last bits": bits[-1], "rates": rates}


def main():
    memory.build()
    real = [i for i, r in enumerate(memory.RULES) if r[0]["part"] == "real rule"]
    big = [i for i in real if memory.RULES[i][1].kind == RHYTHM and memory.RULES[i][4]]
    runs = {i: [] for i in real}
    for indexes, workers in (([i for i in real if i not in big], 4), (big, 2)):
        with Pool(workers, maxtasksperchild=1) as pool:
            for i, run in pool.imap_unordered(one_run, [(i, k) for i in indexes for k in range(memory.REPEATS)]):
                runs[i].append(run)
                print(memory.RULES[i][0]["rule"], memory.RULES[i][4], run["line"], round(run["rates"][-1], 3), flush=True)
    rows = []
    for i in real:
        what, rs = memory.RULES[i][0], runs[i]
        n = min(len(r["rates"]) for r in rs)
        rows.append(dict(what, practice=memory.dial.median([r["line"] for r in rs]), reached=sum(r["line"] is not None for r in rs),
                         **{"tipping point": memory.dial.median([None if r["line"] is None else r["line"] / (what["tries"] - 1 / r["rate at line"]) for r in rs]),
                            "bits at line": memory.dial.median([r.get("bits at line") for r in rs]),
                            "mean rates": np.mean([r["rates"][:n] for r in rs], axis=0).tolist(),
                            "last rate": float(np.median([r["rates"][-1] for r in rs]))}))
        print({k: v for k, v in rows[-1].items() if k != "mean rates"})
    (memory.OUT / "early_points.json").write_text(json.dumps({"checks": memory.CHECKS, "rows": rows}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
