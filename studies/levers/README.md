# Lever studies

Each `L*` folder owns a distinct scientific question. `docs/` preserves its narrative; `evidence/` preserves recorded inputs and results. The [evidence receipt](evidence-receipt.json) binds all 73 original non-Python files. These are historical study editions, not proof that the current model reproduces their optimizers.

Algorithms live in `src/smes/integrated/levers/`. Select the input edition and a new external run directory explicitly:

```sh
PYTHONPATH="$PWD/src" .venv/bin/python -m smes.integrated.levers.cli \
  L04_highfield highfield --inputs "$PWD/studies/levers" --run-dir /absolute/new/highfield
```

The CLI names the selected family and experiment and does not discover or run optimizers during help. Experiments may be expensive. Follow each study's narrative for its arguments and prerequisites. A subsequent stage requires a deliberately selected input edition containing the previous stage's outputs; it never searches unrelated directories.

High-field current laws, temperature-dependent conductor fits, hotspot initial state, cryocooler efficiency, price assumptions, fatigue notch factors and orbital mass constants are explicit evaluation inputs. No experiment changes another study's model functions or default arguments. The cooling study reads the selected recorded `kim_fits.json`; its `fit_kim()` function remains available for deliberate refitting of the original measured workbook. Routine imports do not fit data.

The fixed-design regression fixture preserves original base and modified evaluations for L01, L03, L04, L05, L06 and L11. This verifies numerical compatibility at those designs; it does not claim to rerun optimization or qualify hardware.

`L*/docs/` and `docs/` preserve the original historical study reports and briefs byte-for-byte. Their old source paths and instructions describe the earlier layout; they do not authorize monkeypatching current models. Current execution uses this CLI and explicit parameters.
