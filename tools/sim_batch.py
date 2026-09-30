"""Runs many headless CPU-only matches in parallel and summarises balance.

    python tools/sim_batch.py --matches 40 --jobs 8 [--level 1] [--mode ffa] [--with fox]

Reports win rate per animal (rounds won / rounds played in), average round
length per stage, KOs per animal, and any script errors seen.
"""

from __future__ import annotations

import argparse
import collections
import random
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GODOT = r"C:\Users\phoen\Downloads\Godot_v4.6.2-stable_win64.exe\Godot_v4.6.2-stable_win64_console.exe"
ROOT = Path(__file__).resolve().parent.parent
ANIMALS = ["cow", "ram", "horse", "chicken", "pig", "goat", "goose", "llama", "bunny", "frog", "turkey", "cat", "sheep", "skunk", "possum", "dog", "donkey", "hedgehog", "fox", "raccoon"]


def run_one(seed: int, level: int, mode: str, seconds: int, cpus: int, with_animal: str = "") -> str:
    rng = random.Random(seed)
    animals = [rng.choice(ANIMALS) for _ in range(cpus)]
    if with_animal:
        animals[0] = with_animal  # the other slots stay what this seed would have rolled
    args = [GODOT, "--headless", "--path", str(ROOT), "--fixed-fps", "60", "--",
            "--autotest=sim", f"--cpus={cpus}", f"--seconds={seconds}", f"--seed={seed}",
            f"--level={level}", f"--mode={mode}", "--rounds=3", f"--animals={','.join(animals)}"]
    out = subprocess.run(args, capture_output=True, text=True, timeout=seconds * 2 + 120)
    return out.stdout + out.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matches", type=int, default=24)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--level", type=int, default=1)
    ap.add_argument("--mode", default="ffa")
    ap.add_argument("--seconds", type=int, default=240)
    ap.add_argument("--cpus", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--with", dest="with_animal", default="", help="put this animal in every match (slot 0)")
    a = ap.parse_args()
    seeds = [a.seed + i for i in range(a.matches)]
    with ThreadPoolExecutor(a.jobs) as ex:
        outs = list(ex.map(lambda s: run_one(s, a.level, a.mode, a.seconds, a.cpus, a.with_animal), seeds))
    played = collections.Counter()
    won = collections.Counter()
    kos = collections.Counter()
    falls = collections.Counter()
    self_kos = collections.Counter()
    stage_t = collections.defaultdict(list)
    errors = collections.Counter()
    draws = 0
    rounds = 0
    for out in outs:
        present = []
        for m in re.finditer(r"slot\d (\w+) wins=(\d+) kos=(\d+) falls=(\d+) self=(\d+)", out):
            an = m.group(1)
            present.append(an)
            kos[an] += int(m.group(3))
            falls[an] += int(m.group(4))
            self_kos[an] += int(m.group(5))
        for m in re.finditer(r"ROUND \d+ stage=(\w+) t=([\d.]+) winner=(\w+)", out):
            rounds += 1
            stage_t[m.group(1)].append(float(m.group(2)))
            w = m.group(3)
            if w == "draw":
                draws += 1
            else:
                won[w] += 1
            for an in present:
                played[an] += 1
        for line in out.splitlines():
            if "SCRIPT ERROR" in line or "non-finite" in line:
                errors[line.strip()[:140]] += 1
    print(f"matches={a.matches} rounds={rounds} draws={draws} level={a.level} mode={a.mode}")
    print("animal   rounds  win%   kos  falls  self")
    for an in ANIMALS:
        p = played[an]
        # 4-player FFA: fair share is 1/4 of rounds each animal appears in
        wr = 100.0 * won[an] / p if p else 0.0
        print(f"{an:8} {p:6} {wr:5.1f} {kos[an]:5} {falls[an]:6} {self_kos[an]:5}")
    print("stage     rounds  avg_len  max_len")
    for st, ts in sorted(stage_t.items()):
        print(f"{st:9} {len(ts):6} {sum(ts) / len(ts):7.1f} {max(ts):8.1f}")
    if errors:
        print("ERRORS:")
        for e, n in errors.most_common(10):
            print(f"  {n}x {e}")


if __name__ == "__main__":
    main()
