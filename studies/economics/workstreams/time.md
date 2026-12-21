# Crossover year: what happens as prices fall

Code: `src/smes/integrated/economics/ws_time.py`. Output: `evidence/ws_time.json`.

**Short answer.** At 20 MW, SMES crosses over by 2029–2032 only if supercap prices stop falling. At the historical supercap rate (−3 %/yr real) it never crosses on the central tape path: the gap shrinks to +$0.2M by 2040. Only fast tape crosses, around 2030. At 100 MW at materials cost, SMES leads today, and the lead mostly survives: NbTi's falls from $11.1M to $6.2M by 2040 at the historical rate ($2.6M at DOE's funded-innovation rate).

## Price paths (install year, today's dollars)

| Input | Slow | Central | Fast | Source |
|---|---|---|---|---|
| REBCO tape, $/m (today $18) | −5 %/yr | $10 by 2030, then −7 %/yr | −20 %/yr | REBCO-PRICE.md: price halves per 10× volume (Faraday Factory); fusion demand |
| Supercap, real | flat | −3 %/yr | −6 %/yr | Sourced, see below |
| Converters (both) | −2 %/yr | | | Judgement; mostly cancels |
| NbTi | flat | | | Mature commodity |

**Supercap learning rate, sourced.**
- *Price history.* Maxwell listed its 2,600 F large cell at $54 mid-volume in 2006 ([ECM](https://www.ecmweb.com/power-quality-archive/maxwell-technologies-new-large-cell-ultracapacitors-provide-low-cost-high-dura)), about 2.1 ¢/F. A 3,000 F cell lists at about $55 at quantity 105 on [DigiKey](https://www.digikey.ca/en/products/detail/maxwell-technologies/BCAP3000-P270-K05/3079290) in 2026, about 1.8 ¢/F. That is roughly flat in nominal dollars over 20 years: about −3 %/yr real. Distributor list prices overstate volume prices, but similarly at both ends. A same-model check agrees: the 3.0 V BCAP3000 was about $60 bulk at launch in 2016 ([blog note](https://2600f-supercapacitor.blogspot.com/2016/03/New-3-volt-3000-farad-BCAP3000-Capacitor.html)) and is $54 at quantity 105 on [DigiKey](https://www.digikey.com/en/products/detail/maxwell-technologies/BCAP3000-P300-K04/7201054) today: −1 %/yr nominal, about −4 %/yr real. At $54 a 3.0 V, 3,000 F cell stores 3.75 Wh, so about $14,400/kWh at distributor price; the model's $12,000/kWh assumes a ~17 % volume discount. No public volume price was found.
- *Cost structure.* DOE's [supercapacitor assessment](https://www.energy.gov/sites/default/files/2024-02/10_Technology%20Strategy%20Assessment%20-%20%2310%20Supercapacitors_508_rev.pdf) (2023) puts materials at 71 % of cell cost, mostly activated carbon, and the storage block at $240/kW for 45 s ($19,200/kWh). Its best funded innovation portfolios cut levelized cost 23–26 % over 4–7 years, about −4 to −6 %/yr.
- So: flat (slow), −3 %/yr (central, the historical rate), −6 %/yr (fast, DOE's funded-innovation case). The earlier −5 and −10 %/yr paths were too steep.

Tape is floored at $3/m. Magnet at materials cost (mf 1); revised central inputs otherwise; supercap from the wear model at its central inputs.

## 20 MW, REBCO: SMES − supercap ($M)

| Tape path / supercap path | 2026 | 2030 | 2033 | 2040 | Crossover |
|---|---|---|---|---|---|
| central / flat | +1.63 | +0.22 | −0.13 | −0.80 | 2032 |
| fast / flat | +1.63 | −0.27 | −1.02 | −1.24 | 2029 |
| slow / flat | +1.63 | +1.04 | +0.69 | −0.03 | 2040 |
| central / −3 %/yr | +1.63 | +0.54 | +0.41 | +0.18 | none |
| fast / −3 %/yr | +1.63 | +0.05 | −0.49 | −0.26 | 2030 |
| slow / −3 %/yr | +1.63 | +1.36 | +1.22 | +0.94 | none |
| central / −6 %/yr | +1.63 | +0.83 | +0.87 | +0.88 | none |
| fast / −6 %/yr | +1.63 | +0.35 | −0.03 | +0.44 | brief, 2033 |

## 100 MW, 0.1 Hz rule, materials cost: SMES − supercap ($M)

| Magnet / supercap path | 2026 | 2030 | 2040 |
|---|---|---|---|
| NbTi / flat | −11.1 | −11.1 | −11.0 |
| NbTi / −3 %/yr | −11.1 | −9.5 | −6.2 |
| NbTi / −6 %/yr | −11.1 | −8.1 | −2.6 |
| REBCO central tape / −3 %/yr | −2.0 | −4.2 | −5.0 |
| REBCO slow tape / −6 %/yr | −2.0 | +0.2 | +1.6 |

These 100 MW numbers are at materials cost. A built coil costs 2–3× that (nbti-100mw.md), which uses up most of the NbTi lead today.

## What it means

- **Watch the supercap learning rate, not just tape.** It is the swing variable. History says about −3 %/yr real; DOE's funded-innovation case says up to about −6 %/yr.
- **Gaps grow again after about 2034 on the fast tape path,** because tape hits its floor while supercaps keep falling. Tape learning helps only while the magnet is still tape-dominated.
- **For the 100 MW case, timing matters.** A NbTi coil has to be built early, while supercaps are still expensive. A REBCO coil's case improves as tape falls.

## Caveats

- The tape paths beyond 2030 and the supercap paths are extrapolations of sourced anchors, not forecasts.
- Each year is priced on its own. There is no learning-by-doing for the magnet build, which would favour SMES further.
- The magnet stays at materials cost throughout. The real question at 100 MW is whether the build factor falls faster than the supercap price.
