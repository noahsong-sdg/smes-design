# Integrated magnet studies

`evidence/` contains preserved reference designs, the field surrogate and analytic reports. `inputs/data.csv` is the selected built-magnet cost dataset. These inputs are read-only; new calculations select external output ownership.

With `PYTHONPATH="$PWD/src"`:

```sh
.venv/bin/python -m smes.integrated.optimize --run-dir /absolute/new/design-study
.venv/bin/python -m smes.integrated.field_surrogate --output-dir /absolute/new/field-table
.venv/bin/python -m smes.integrated.field_surrogate_extend --input /absolute/selected/field_surrogate.npz --output-dir /absolute/new/extended-table
.venv/bin/python -m smes.integrated.magnet_cost.fit --output-dir /absolute/new/cost-fit
.venv/bin/python -m smes.integrated.magnet_cost.apply --inputs "$PWD/studies" --output-dir /absolute/new/cost-comparison
```

These are explicit scientific calculations. Routine verification uses `./rebuild.sh quick` and does not regenerate their results. See [current economics](../economics/RESULTS.md), [campaign catalogue](../../data/README.md), and [recorded releases](../../releases/README.md) for the appropriate result owner.
