# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **42450** (de 333 partits). Tirs clutch: **1534**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 26296 · tirs d'avaluació: 16154

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6663 | 0.2367 | -3.97% |
| % de la lliga per zona | 0.6409 | 0.2245 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6560 | 0.2287 | -2.36% |
| **Model** | 0.6280 | 0.2183 | +2.02% |

Millora del model sobre el % de lliga per zona: 0.0129 de log-loss per tir (IC95% per bootstrap de partits: 0.0095 a 0.0164; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6280
- Model original (sense distància ni context de jugada): 0.6397
- Sense rival: 0.6283
- Sense moment: 0.6279
- Sense jugadora: 0.6289
- Sense distància exacta: 0.6332
- Sense segona oportunitat: 0.6285
- Sense temps de possessió: 0.6283
- Sense contraatac després de robatori: 0.6293

Només jugadores amb ≥60 tirs a l'entrenament (5363 tirs d'avaluació): lliga 0.6467 · jugadora crua 0.6728 · model 0.6322

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 5098 | 0.6542 | 0.6624 | 0.6388 |
| challenge | 3924 | 0.6475 | 0.6654 | 0.6315 |
| lf2a | 3597 | 0.6297 | 0.6512 | 0.6200 |
| lf2b | 3535 | 0.6259 | 0.6412 | 0.6166 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.5% | 26.7% | 1596 |
| 25.5% | 27.6% | 1620 |
| 27.6% | 28.3% | 1609 |
| 29.6% | 28.6% | 1615 |
| 31.7% | 32.5% | 1613 |
| 34.6% | 32.8% | 1611 |
| 39.6% | 37.7% | 1615 |
| 47.3% | 45.1% | 1621 |
| 56.1% | 55.5% | 1628 |
| 69.5% | 69.3% | 1628 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 11184 | +0.4 pp (-1.2 a +2.0) | +0.3 pp |
| Q2 | 10700 | -0.1 pp (-1.7 a +1.5) | +0.4 pp |
| Q3 | 10190 | +0.6 pp (-1.0 a +2.2) | +0.6 pp |
| Q4 | 8806 | +0.4 pp (-1.3 a +2.0) | +1.0 pp |
| Prorroga | 36 | -0.7 pp (-3.8 a +2.4) | -1.0 pp |
| Clutch | 1534 | -0.6 pp (-2.6 a +1.4) | -1.3 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.6 | +17.8 | +19.2 | +15.3 |
| Contraatac després de robatori (s'hi suma transició) | +20.9 | +11.1 | +13.3 | +13.3 |
| Transició (0-7 s de possessió) | +8.1 | +7.3 | +4.3 | +1.1 |
| 15-20 s de possessió | -4.6 | -3.9 | -0.5 | -0.6 |
| 21 s o més de possessió | -9.5 | -9.7 | -5.5 | -2.9 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.3 a +3.6 pp · rival×grup de zona: -2.2 a +1.7 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.8 a +3.2 pp · rival×grup de zona: -0.9 a +0.7 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.7 a +3.3 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.7 a +3.2 pp · rival×grup de zona: -1.7 a +1.0 pp
