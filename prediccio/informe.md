# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **38147** (de 299 partits). Tirs clutch: **1358**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 25766 · tirs d'avaluació: 12381

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6669 | 0.2370 | -4.07% |
| % de la lliga per zona | 0.6408 | 0.2244 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6566 | 0.2283 | -2.47% |
| **Model** | 0.6265 | 0.2177 | +2.24% |

Millora del model sobre el % de lliga per zona: 0.0143 de log-loss per tir (IC95% per bootstrap de partits: 0.0105 a 0.0182; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6265
- Model original (sense distància ni context de jugada): 0.6397
- Sense rival: 0.6265
- Sense moment: 0.6263
- Sense jugadora: 0.6277
- Sense distància exacta: 0.6326
- Sense segona oportunitat: 0.6271
- Sense temps de possessió: 0.6271
- Sense contraatac després de robatori: 0.6276

Només jugadores amb ≥60 tirs a l'entrenament (3919 tirs d'avaluació): lliga 0.6463 · jugadora crua 0.6714 · model 0.6275

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 4087 | 0.6566 | 0.6627 | 0.6397 |
| challenge | 2915 | 0.6479 | 0.6635 | 0.6273 |
| lf2a | 2716 | 0.6249 | 0.6473 | 0.6151 |
| lf2b | 2663 | 0.6250 | 0.6492 | 0.6169 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.6% | 25.2% | 1235 |
| 25.5% | 28.4% | 1240 |
| 27.7% | 29.3% | 1237 |
| 29.6% | 29.1% | 1239 |
| 31.7% | 31.5% | 1229 |
| 34.6% | 32.6% | 1235 |
| 39.4% | 38.7% | 1235 |
| 46.7% | 45.4% | 1243 |
| 55.5% | 54.2% | 1246 |
| 69.0% | 71.3% | 1243 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 10070 | +0.4 pp (-1.2 a +2.1) | -0.2 pp |
| Q2 | 9601 | -0.1 pp (-1.7 a +1.6) | +0.4 pp |
| Q3 | 9141 | +0.5 pp (-1.1 a +2.1) | +0.1 pp |
| Q4 | 7946 | +0.3 pp (-1.4 a +2.0) | +1.0 pp |
| Prorroga | 31 | -0.4 pp (-3.5 a +2.7) | -0.6 pp |
| Clutch | 1358 | -0.9 pp (-3.0 a +1.1) | -1.0 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.1 | +17.9 | +19.1 | +14.9 |
| Contraatac després de robatori (s'hi suma transició) | +21.0 | +10.6 | +10.5 | +11.5 |
| Transició (0-7 s de possessió) | +8.2 | +7.5 | +3.3 | +1.3 |
| 15-20 s de possessió | -4.6 | -3.1 | -1.2 | -1.1 |
| 21 s o més de possessió | -10.1 | -10.0 | -6.9 | -3.4 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.3 a +3.3 pp · rival×grup de zona: -1.9 a +1.6 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.5 a +3.3 pp · rival×grup de zona: -0.8 a +0.7 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.7 a +3.2 pp · rival×grup de zona: -1.1 a +1.6 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.6 a +3.3 pp · rival×grup de zona: -1.5 a +1.1 pp
