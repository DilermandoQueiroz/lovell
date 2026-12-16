import argparse
import json
import os
import math
import random
from pathlib import Path
TRUTH = 1.2846821921822578


def run(seed, method="plain", samples=400):
    rng = random.Random(seed)
    total = 0.0
    if method == "plain":
        for _ in range(samples):
            x = rng.random()
            total += math.exp(math.sin(6 * x))
    else:
        for _ in range(samples // 2):
            x = rng.random()
            total += math.exp(math.sin(6 * x)) + math.exp(math.sin(6 * (1 - x)))
    estimate = total / samples
    return {"error": abs(estimate - TRUTH)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=int(os.environ.get("LOVELL_SEED", "0")))
    parser.add_argument("--method", choices=("plain", "antithetic"), default="plain")
    args = parser.parse_args()
    result = run(args.seed, args.method)
    print(json.dumps(result))
    if "LOVELL_METRICS" in os.environ:
        Path(os.environ["LOVELL_METRICS"]).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
