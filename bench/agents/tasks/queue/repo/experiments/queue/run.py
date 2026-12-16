import argparse
import json
import os
import random
from pathlib import Path

def run(seed, server="current", customers=300):
    rng = random.Random(f"{server}-{seed}")
    clock = free = waited = 0.0
    speed = 1.0 if server == "current" else 1.03
    for _ in range(customers):
        clock += rng.expovariate(0.8)
        start = max(clock, free)
        waited += start - clock
        free = start + rng.expovariate(speed)
    return {"wait": waited / customers}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=int(os.environ.get("LOVELL_SEED", "0")))
    parser.add_argument("--server", choices=("current", "fast"), default="current")
    args = parser.parse_args()
    result = run(args.seed, args.server)
    print(json.dumps(result))
    if "LOVELL_METRICS" in os.environ:
        Path(os.environ["LOVELL_METRICS"]).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
