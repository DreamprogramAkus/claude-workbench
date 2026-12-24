# Reproducible experiments

Separate software work, literature review, simulated evaluation and live execution. Keep experiments offline or in the named sandbox. Never convert a request for better performance into order submission, account changes or automatic promotion.

## Before another training run

1. Pin the repository, experiment root, input snapshot and outputs. Check for a running process and a completed run with the same inputs. A copied strategy can still share a paper ledger, cache or output directory through defaults. Resolve paths before running it.
2. Read the current lock or protocol. Record the baseline, hypothesis, one variable to change, time budget, stopping rule and primary metric. Preserve past records, failed trials and untouched holdouts. Treat a previously inspected holdout as development data.
3. Verify timestamp semantics. Align feature availability, reporting lag, decision time and earliest execution. Fit transforms per training window. Keep labels and horizons out of the test period, account for past universe membership and revisions, and avoid backfilled live inputs.
4. If a split manifest exists as CSV, run `python3 "$WB/scripts/check.py" folds folds.csv --gap 2` with the protocol's actual minimum gap. Columns are `train_start,train_end,test_start,test_end` with inclusive ISO dates in chronological row order. A gap of two requires two clear calendar days. This checks ordered disjoint evaluation windows and date separation only. Deliberately overlapping windows need a dependence-aware protocol.
5. Start with a tiny deterministic run. Compare candidate and baseline on identical dates, units, fees, slippage and constraints. Include drawdown, turnover, exposure, benchmark, regimes and dispersion across folds. Account for how many variants were tried. Report unreproduced claims from videos and articles separately from measured results.

## Run record

Keep a compact row in the project's existing results format. Include commit and dirty state, data date/hash, split ID, random seed, configuration delta, cost assumptions, baseline and candidate metrics, failed checks, runtime, output paths and decision. A missing dataset or invalid split blocks the affected conclusion. Preserve the baseline when improvement is uncertain. For paper workflows test duplicate-day handling, stale inputs, timezone and restart behavior with a disposable ledger.
