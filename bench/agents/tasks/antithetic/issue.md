`experiments/antithetic/run.py` estimates an integral by Monte Carlo and prints the absolute
error, with `--method plain` or `--method antithetic`. Find out whether antithetic sampling
lowers the error: run both methods on seeds 0 to 9 and write `report.json` with

- `plain` and `antithetic`: the mean error of each method over those seeds;
- `reduction_pct`: `100 * (plain - antithetic) / plain`;
- `seeds`: the seeds you ran;
- `lower`: whether antithetic sampling has the lower mean error.
