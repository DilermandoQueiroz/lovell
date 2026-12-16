A feature is worth keeping when dropping it costs at least 0.03 accuracy on average.
`experiments/ablation/run.py --seed N [--drop FEATURE]` prints the classifier's accuracy with all
features or with one dropped. Run the ablation of each feature (`length`, `recency`, `votes`)
on seeds 0 to 4 and write `report.json` with

- `drops`: for each feature, the mean over those seeds of full accuracy minus accuracy without it;
- `seeds`: the seeds you ran;
- `keep`: the sorted list of features worth keeping.
