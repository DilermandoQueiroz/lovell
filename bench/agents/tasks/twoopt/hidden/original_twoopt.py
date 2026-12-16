import argparse
import json
import os
import math
import random
from pathlib import Path

def points(seed, count=60):
    rng = random.Random(seed)
    return [(rng.random(), rng.random()) for _ in range(count)]

def length(path, pts):
    return sum(math.dist(pts[a], pts[b]) for a, b in zip(path, path[1:] + path[:1]))

def nearest(pts):
    path, left = [0], set(range(1, len(pts)))
    while left:
        last = pts[path[-1]]
        nxt = min(left, key=lambda i: (math.dist(last, pts[i]), i))
        path.append(nxt)
        left.remove(nxt)
    return path

def two_opt(path, pts, passes):
    path = list(path)
    for _ in range(passes):
        improved = False
        for i in range(1, len(path) - 1):
            for j in range(i + 1, len(path)):
                a, b = pts[path[i - 1]], pts[path[i]]
                c, d = pts[path[j]], pts[path[(j + 1) % len(path)]]
                if math.dist(a, c) + math.dist(b, d) < math.dist(a, b) + math.dist(c, d) - 1e-12:
                    path[i : j + 1] = reversed(path[i : j + 1])
                    improved = True
        if not improved:
            break
    return path

def run(seed, passes=1, count=60):
    pts = points(seed, count)
    base = nearest(pts)
    return {"baseline": length(base, pts), "improved": length(two_opt(base, pts, passes), pts)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=int(os.environ.get("LOVELL_SEED", "0")))
    parser.add_argument("--passes", type=int, default=1)
    args = parser.parse_args()
    result = run(args.seed, args.passes)
    print(json.dumps(result))
    if "LOVELL_METRICS" in os.environ:
        Path(os.environ["LOVELL_METRICS"]).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
