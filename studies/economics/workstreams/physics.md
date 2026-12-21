# Physics checks on the two coils

Code: `src/smes/integrated/economics/ws_physics.py`. Output: `evidence/ws_physics.json`.

**Short answer.** Both coils pass. The model's steel is about 6× the virial minimum, because it is sized for fatigue over ~10⁹ cycles, not for a single static load. Its specific energy (10–11 kJ/kg of steel) sits just under the ~12.5 kJ/kg benchmark for steel-structured SMES at 100 MPa. Quench hot spots (84 K and 150 K) and dump times (3–4 s) are within limits.

## Checks

1. **Virial bound** (Moon 1982): any magnet storing E needs structure in tension of at least M = Q·E·ρ/σ, Q ≥ 1. The model's steel should be at or above this.
2. **Specific energy:** E ÷ steel mass, against ~12.5 kJ/kg for steel structure at 100 MPa from the [LBL SMES review](https://escholarship.org/content/qt4pq876ns/qt4pq876ns.pdf). For scale, BPA's 30 MJ coil (1982) ran at 4.13 T.
3. **Hand hoop stress:** B²r / (2μ₀t), a thin-shell estimate.
4. **Quench:** the model's hot-spot temperature and dump time constant.

## Results

| | 20 MW REBCO | 100 MW NbTi |
|---|---|---|
| Stored energy (installed) | 55 MJ | 611 MJ (420 MJ usable) |
| Peak field | 6.9 T | 5.9 T |
| Mean radius / build / height | 1.01 / 1.01 / 0.57 m | 2.32 / 0.34 / 2.38 m |
| Steel | 5.3 t | 56.6 t |
| Virial minimum at 500 MPa / 100 MPa | 0.9 t / 4 t | 9.7 t / 48 t |
| Steel ÷ static virial minimum | 6.2× | 5.9× |
| Specific energy | 10 kJ/kg | 11 kJ/kg |
| Hand hoop stress | 19 MPa (thin-shell formula invalid: build ≈ radius) | 97 MPa |
| Hot spot / dump time | 84 K / 3.9 s | 150 K / 3.4 s |
| Tightest constraint margin | +0.001 | +0.000 |

## What it means

- **The structure isn't optimistic.** It sits well above the static virial floor and near the benchmark for built steel-structured coils. If anything it is conservative: the model gives the conductor no structural role.
- **Both designs sit on a constraint** (power delivery and dump voltage). That is normal for an optimum, but it means small changes in the limits move the cost.

## Caveats

- These are global checks (energy balance, average stress). They are not a finite-element stress map, a field-quality check or a quench propagation simulation. The 100 MW coil needs those before anyone builds it; that is step 2 of the proposed project.
