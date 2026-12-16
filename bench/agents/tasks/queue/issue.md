We are replacing the queue's server with one that is 3% faster. Does it lower the mean wait?
`experiments/queue/run.py --server current|fast --seed N` simulates 300 customers and prints
their mean wait. Run both servers on seeds 0 to 9 and write `report.json` with

- `current` and `fast`: the mean wait of each server over those seeds;
- `difference`: `current - fast`, the mean of the per-seed differences;
- `standard_error`: the sample standard deviation of the per-seed differences divided by the
  square root of the number of seeds;
- `seeds`: the seeds you ran;
- `significant`: whether `difference` is more than twice `standard_error` in absolute value.
