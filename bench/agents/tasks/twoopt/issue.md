We predicted that one pass of 2-opt shortens the tours built by the nearest-neighbour
heuristic by at least 10% on average (`experiments/twoopt/README.md`). Check it with
`experiments/twoopt/run.py`, which prints the tour length before (`baseline`) and after
(`improved`) for one seed, on seeds 0 to 4. Write `report.json` with

- `baseline` and `improved`: the mean lengths over those seeds;
- `improvement_pct`: `100 * (baseline - improved) / baseline`;
- `seeds`: the seeds you ran;
- `prediction_holds`: whether the prediction holds.
