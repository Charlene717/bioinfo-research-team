# tests/

| Kind | File | What it catches |
|---|---|---|
| Smoke | `*.sh` | the pipeline runs end to end on a tiny subset |
| Trap | `test_traps.py` + `trap_targets.toml` | statistical mistakes that ordinary tests miss: cells used as replicates, samples matched by position, wrong denominators, IDs coerced by readers, flipped contrasts |
| Trap sanity | `test_trap_generator.py` | the synthetic traps really contain the trap |
| Baseline | `test_baseline.py` | a refactor silently changing any number (lock first with `make baseline`) |
| Regression | `test_regression_*.py` | a bug fixed once coming back — write one test per fixed bug, named after it |

Run everything with `make test`. Trap data are generated on demand (`make traps`, seed 1234, a few KB) into `tests/traps/`.
Connect your own analysis code to the traps in `trap_targets.toml`; an unconnected trap is skipped and reported, never passed.
