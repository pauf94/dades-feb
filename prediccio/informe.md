# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **47485** (de 373 partits). Tirs clutch: **1679**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 26426 · tirs d'avaluació: 21059

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6674 | 0.2372 | -3.90% |
| % de la lliga per zona | 0.6423 | 0.2251 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6563 | 0.2293 | -2.17% |
| **Model** | 0.6302 | 0.2194 | +1.89% |

Millora del model sobre el % de lliga per zona: 0.0121 de log-loss per tir (IC95% per bootstrap de partits: 0.0091 a 0.0150; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6302
- Model original (sense distància ni context de jugada): 0.6411
- Sense rival: 0.6305
- Sense moment: 0.6300
- Sense jugadora: 0.6312
- Sense distància exacta: 0.6353
- Sense segona oportunitat: 0.6307
- Sense temps de possessió: 0.6304
- Sense contraatac després de robatori: 0.6316

Només jugadores amb ≥60 tirs a l'entrenament (6952 tirs d'avaluació): lliga 0.6491 · jugadora crua 0.6735 · model 0.6374

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 7065 | 0.6537 | 0.6632 | 0.6388 |
| challenge | 5067 | 0.6459 | 0.6626 | 0.6322 |
| lf2a | 4479 | 0.6366 | 0.6556 | 0.6273 |
| lf2b | 4448 | 0.6261 | 0.6389 | 0.6172 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.6% | 26.9% | 2089 |
| 25.6% | 28.7% | 2113 |
| 27.8% | 28.6% | 2091 |
| 29.7% | 29.0% | 2104 |
| 31.8% | 31.7% | 2106 |
| 34.7% | 34.2% | 2098 |
| 39.7% | 37.2% | 2102 |
| 47.3% | 45.2% | 2113 |
| 56.0% | 55.5% | 2120 |
| 69.3% | 69.5% | 2123 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 12536 | +0.5 pp (-1.1 a +2.1) | +0.6 pp |
| Q2 | 11956 | +0.3 pp (-1.3 a +1.9) | +0.5 pp |
| Q3 | 11398 | +0.9 pp (-0.7 a +2.5) | +0.8 pp |
| Q4 | 9874 | +0.0 pp (-1.6 a +1.7) | +1.0 pp |
| Prorroga | 42 | -1.1 pp (-4.1 a +2.0) | -1.4 pp |
| Clutch | 1679 | -0.7 pp (-2.7 a +1.2) | -1.4 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.6 | +15.8 | +19.9 | +16.9 |
| Contraatac després de robatori (s'hi suma transició) | +21.4 | +14.8 | +13.1 | +12.7 |
| Transició (0-7 s de possessió) | +7.3 | +5.4 | +1.2 | +1.5 |
| 15-20 s de possessió | -5.1 | -4.4 | -1.7 | -0.7 |
| 21 s o més de possessió | -9.6 | -9.8 | -5.7 | -2.8 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.3 a +3.5 pp · rival×grup de zona: -2.3 a +1.5 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.9 a +3.5 pp · rival×grup de zona: -0.8 a +0.9 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.8 a +3.6 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.8 a +3.3 pp · rival×grup de zona: -1.7 a +1.2 pp
