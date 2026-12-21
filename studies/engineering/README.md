# Engineering cases

`reference/` contains the pre-migration parameter and calibration snapshots. They are read-only study inputs, not the destination for a new calculation. Existing recorded results remain evidence of their original case; creating a case does not reproduce those results.

From the project environment, with the package installed or `PYTHONPATH=$PWD/src`:

```sh
python -m smes.engineering.cli create --run-dir /absolute/fresh-case
python -m smes.engineering.cli run analysis --run-dir /absolute/fresh-case
python -m smes.engineering.cli cad --backend cadquery --run-dir /absolute/fresh-case --output-dir /absolute/fresh-cad
```

Pass `create --target target.json` to select another sizing target. A case owns `target.json`, `calibration.json`, `params.json`, and `out/`. Creating an existing case fails instead of overwriting its inputs. Analysis commands preserve their scientific calculations and prerequisite ordering; for example, protection needs the case's tape-band results, and MuJoCo needs its analysis and quench results. They do not run automatically when displaying command help.

CadQuery uses `.venv`; detailed build123d uses the separate `.venv-build123d` environment:

```sh
PYTHONPATH=$PWD/src .venv-build123d/bin/python -m smes.engineering.cli cad --backend build123d-detail --run-dir /absolute/fresh-case --output-dir /absolute/fresh-detail-cad
```

Keep the two OCP providers separate. Source directories, symlink aliases into source, and retained campaign directories cannot be selected as writable engineering cases. Scientific reference datasets remain in the project's `data/` tree; each case owns only its selected inputs and generated outputs.
