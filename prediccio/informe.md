# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **41920** (de 329 partits). Tirs clutch: **1476**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 25766 · tirs d'avaluació: 16154

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6663 | 0.2367 | -3.96% |
| % de la lliga per zona | 0.6409 | 0.2245 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6567 | 0.2286 | -2.45% |
| **Model** | 0.6280 | 0.2184 | +2.02% |

Millora del model sobre el % de lliga per zona: 0.0129 de log-loss per tir (IC95% per bootstrap de partits: 0.0095 a 0.0164; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6280
- Model original (sense distància ni context de jugada): 0.6397
- Sense rival: 0.6283
- Sense moment: 0.6279
- Sense jugadora: 0.6291
- Sense distància exacta: 0.6332
- Sense segona oportunitat: 0.6285
- Sense temps de possessió: 0.6283
- Sense contraatac després de robatori: 0.6293

Només jugadores amb ≥60 tirs a l'entrenament (5085 tirs d'avaluació): lliga 0.6486 · jugadora crua 0.6744 · model 0.6336

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 5098 | 0.6542 | 0.6624 | 0.6389 |
| challenge | 3924 | 0.6475 | 0.6654 | 0.6315 |
| lf2a | 3597 | 0.6297 | 0.6512 | 0.6201 |
| lf2b | 3535 | 0.6261 | 0.6442 | 0.6165 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.5% | 26.0% | 1604 |
| 25.5% | 28.0% | 1615 |
| 27.7% | 28.6% | 1612 |
| 29.6% | 29.0% | 1616 |
| 31.7% | 31.8% | 1607 |
| 34.6% | 32.7% | 1609 |
| 39.5% | 38.2% | 1614 |
| 47.2% | 45.4% | 1620 |
| 56.0% | 55.2% | 1629 |
| 69.5% | 69.4% | 1628 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 11050 | +0.4 pp (-1.2 a +2.0) | -0.0 pp |
| Q2 | 10567 | -0.1 pp (-1.7 a +1.5) | +0.3 pp |
| Q3 | 10062 | +0.5 pp (-1.2 a +2.1) | +0.3 pp |
| Q4 | 8731 | +0.3 pp (-1.4 a +1.9) | +0.9 pp |
| Prorroga | 34 | -0.6 pp (-3.7 a +2.5) | -0.9 pp |
| Clutch | 1476 | -0.6 pp (-2.6 a +1.4) | -0.9 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.6 | +17.3 | +18.6 | +14.2 |
| Contraatac després de robatori (s'hi suma transició) | +20.8 | +11.3 | +12.9 | +12.8 |
| Transició (0-7 s de possessió) | +8.1 | +7.0 | +4.4 | +1.2 |
| 15-20 s de possessió | -4.7 | -3.8 | -0.4 | -0.7 |
| 21 s o més de possessió | -9.6 | -9.7 | -5.4 | -2.9 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.3 a +3.6 pp · rival×grup de zona: -2.2 a +1.7 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.8 a +3.2 pp · rival×grup de zona: -0.9 a +0.7 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.7 a +3.3 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.7 a +3.2 pp · rival×grup de zona: -1.7 a +1.1 pp
