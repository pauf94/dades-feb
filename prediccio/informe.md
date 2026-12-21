# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **46253** (de 363 partits). Tirs clutch: **1636**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 26296 · tirs d'avaluació: 19957

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6663 | 0.2367 | -3.80% |
| % de la lliga per zona | 0.6419 | 0.2249 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6559 | 0.2290 | -2.19% |
| **Model** | 0.6301 | 0.2193 | +1.83% |

Millora del model sobre el % de lliga per zona: 0.0118 de log-loss per tir (IC95% per bootstrap de partits: 0.0088 a 0.0148; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6301
- Model original (sense distància ni context de jugada): 0.6406
- Sense rival: 0.6303
- Sense moment: 0.6300
- Sense jugadora: 0.6311
- Sense distància exacta: 0.6347
- Sense segona oportunitat: 0.6306
- Sense temps de possessió: 0.6303
- Sense contraatac després de robatori: 0.6314

Només jugadores amb ≥60 tirs a l'entrenament (6627 tirs d'avaluació): lliga 0.6481 · jugadora crua 0.6732 · model 0.6361

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 6096 | 0.6537 | 0.6623 | 0.6394 |
| challenge | 4934 | 0.6462 | 0.6635 | 0.6328 |
| lf2a | 4479 | 0.6366 | 0.6556 | 0.6273 |
| lf2b | 4448 | 0.6261 | 0.6389 | 0.6172 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.5% | 27.5% | 1979 |
| 25.5% | 28.1% | 2001 |
| 27.6% | 28.2% | 1984 |
| 29.6% | 28.9% | 1993 |
| 31.7% | 32.3% | 1993 |
| 34.6% | 33.1% | 1992 |
| 39.5% | 37.3% | 1992 |
| 47.2% | 45.0% | 2002 |
| 55.9% | 54.4% | 2010 |
| 69.3% | 69.2% | 2012 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 12197 | +0.5 pp (-1.1 a +2.1) | +0.3 pp |
| Q2 | 11650 | +0.2 pp (-1.4 a +1.8) | +0.6 pp |
| Q3 | 11099 | +0.9 pp (-0.7 a +2.5) | +0.4 pp |
| Q4 | 9629 | -0.1 pp (-1.7 a +1.5) | +1.1 pp |
| Prorroga | 42 | -1.1 pp (-4.2 a +2.0) | -1.4 pp |
| Clutch | 1636 | -0.5 pp (-2.5 a +1.5) | -1.1 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +1.8 | +16.5 | +19.6 | +16.8 |
| Contraatac després de robatori (s'hi suma transició) | +20.9 | +14.5 | +13.6 | +12.8 |
| Transició (0-7 s de possessió) | +8.0 | +5.4 | +1.4 | +1.1 |
| 15-20 s de possessió | -4.9 | -4.4 | -2.1 | -0.5 |
| 21 s o més de possessió | -9.4 | -9.6 | -5.9 | -2.7 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.4 a +3.5 pp · rival×grup de zona: -2.1 a +1.5 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.8 a +3.5 pp · rival×grup de zona: -0.8 a +0.8 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.8 a +3.6 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.8 a +3.3 pp · rival×grup de zona: -1.7 a +1.2 pp
