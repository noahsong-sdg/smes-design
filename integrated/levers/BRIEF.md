# Steelman levers: shared brief

Project: toroidal REBCO SMES, /Users/noahs/omega/explorations/smes-design (local git; NEVER add a remote or push; do NOT commit — the coordinator commits).
Python: /Users/noahs/omega/explorations/smes-design/.venv/bin/python

Integrated model: integrated/model.py `evaluate(x, app)` (apps: ai_smoothing, navy_pulse, orbital_dc, energy_10MJ).
Optimiser: integrated/optimize.py (differential evolution, penalty constraints). Results: integrated/optimize.json. Cross-check: integrated/check.py (16/16 pass).
Physics/assumption record: FIDELITY-AUDIT.md (read the "Integrated model" and "Orbital" sections first).

Baseline (cowound detection):
- navy_pulse: 8.9 t, 1.1 kJ/kg, weld fatigue binds (SF 1.00), case stress only 88 MPa vs 500 allowed, structure 65 % of mass.
- orbital_dc: ~45 t for 40 MJ usable, 0.9 kJ/kg, structure 69 %, weld SF 1.02.
- ai_smoothing: TCO $27.0M (point design $31.8M).
- Competitor: supercapacitor packs ~7–10 kJ/kg (verify and source this if your lever compares on it).
Virial ceiling: E/M_struct <= sigma/(Q*rho); steel ~63 kJ/kg / Q.

Rules
1. Intellectual honesty first. State a kill criterion BEFORE computing, and report it plainly if the lever fails. Source every new constant (URL or paper); mark anything unsourced ASSUMED.
2. Work ONLY in your folder integrated/levers/<your_folder>/. Do not edit model.py, optimize.py, check.py or anything outside your folder. Import the model read-only; to change physics, wrap or subclass in your own file (e.g. monkeypatch a copy of constants inside your script).
3. Keep memory low: no Docker / Code_Aster (a navy Code_Aster run is already using it). magpylib, scipy and numpy are fine. Keep optimisation runs under ~15 min (smaller popsize/maxiter is fine).
4. Deliverable: integrated/levers/<your_folder>/RESULTS.md with:
   - the claim
   - kill criterion
   - method
   - numbers vs baseline (kJ/kg, mass, TCO as relevant)
   - verdict (survives / killed / inconclusive)
   - what it would take to test for real
   Plus your scripts. Under ~1 page. Final reply: 5-line summary with the headline number and verdict.
