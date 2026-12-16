import argparse
import json
import os
import random
from pathlib import Path

WEIGHTS = {"length": 1.0, "recency": 0.55, "votes": 0.5}

def dataset(seed, rows=400):
    rng = random.Random(seed)
    data = []
    for _ in range(rows):
        features = {name: rng.gauss(0, 1) for name in WEIGHTS}
        score = sum(WEIGHTS[name] * value for name, value in features.items()) + rng.gauss(0, 0.8)
        data.append((features, score > 0))
    return data

def accuracy(data, dropped=None):
    hits = 0
    for features, label in data:
        score = sum(WEIGHTS[name] * value for name, value in features.items() if name != dropped)
        hits += (score > 0) == label
    return hits / len(data)

def run(seed, dropped=None):
    return {"accuracy": accuracy(dataset(seed), dropped)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=int(os.environ.get("LOVELL_SEED", "0")))
    parser.add_argument("--drop", choices=("length", "recency", "votes"), default=None)
    args = parser.parse_args()
    result = run(args.seed, args.drop)
    print(json.dumps(result))
    if "LOVELL_METRICS" in os.environ:
        Path(os.environ["LOVELL_METRICS"]).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
