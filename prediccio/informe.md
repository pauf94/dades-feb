# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **47220** (de 371 partits). Tirs clutch: **1675**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 26426 · tirs d'avaluació: 20794

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6671 | 0.2371 | -3.86% |
| % de la lliga per zona | 0.6423 | 0.2251 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6562 | 0.2292 | -2.16% |
| **Model** | 0.6302 | 0.2194 | +1.89% |

Millora del model sobre el % de lliga per zona: 0.0121 de log-loss per tir (IC95% per bootstrap de partits: 0.0091 a 0.0151; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6302
- Model original (sense distància ni context de jugada): 0.6411
- Sense rival: 0.6305
- Sense moment: 0.6301
- Sense jugadora: 0.6312
- Sense distància exacta: 0.6352
- Sense segona oportunitat: 0.6307
- Sense temps de possessió: 0.6304
- Sense contraatac després de robatori: 0.6316

Només jugadores amb ≥60 tirs a l'entrenament (6885 tirs d'avaluació): lliga 0.6490 · jugadora crua 0.6736 · model 0.6375

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 6933 | 0.6537 | 0.6630 | 0.6387 |
| challenge | 4934 | 0.6462 | 0.6628 | 0.6327 |
| lf2a | 4479 | 0.6366 | 0.6556 | 0.6273 |
| lf2b | 4448 | 0.6261 | 0.6389 | 0.6172 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.6% | 27.0% | 2063 |
| 25.6% | 28.8% | 2086 |
| 27.7% | 28.3% | 2065 |
| 29.7% | 29.0% | 2077 |
| 31.8% | 31.7% | 2079 |
| 34.7% | 34.1% | 2071 |
| 39.7% | 37.3% | 2076 |
| 47.3% | 45.0% | 2087 |
| 55.9% | 55.2% | 2094 |
| 69.3% | 69.4% | 2097 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 12463 | +0.6 pp (-1.0 a +2.2) | +0.6 pp |
| Q2 | 11894 | +0.3 pp (-1.3 a +1.9) | +0.5 pp |
| Q3 | 11329 | +0.9 pp (-0.7 a +2.5) | +0.8 pp |
| Q4 | 9817 | +0.0 pp (-1.6 a +1.6) | +1.0 pp |
| Prorroga | 42 | -1.1 pp (-4.2 a +2.0) | -1.4 pp |
| Clutch | 1675 | -0.8 pp (-2.7 a +1.2) | -1.5 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.2 | +15.7 | +20.0 | +17.1 |
| Contraatac després de robatori (s'hi suma transició) | +21.2 | +14.8 | +13.4 | +13.0 |
| Transició (0-7 s de possessió) | +7.5 | +5.4 | +1.0 | +1.3 |
| 15-20 s de possessió | -5.2 | -4.4 | -1.7 | -0.6 |
| 21 s o més de possessió | -9.7 | -9.8 | -5.7 | -2.8 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.4 a +3.5 pp · rival×grup de zona: -2.3 a +1.4 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.9 a +3.5 pp · rival×grup de zona: -0.9 a +0.9 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.8 a +3.6 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.8 a +3.3 pp · rival×grup de zona: -1.7 a +1.2 pp
