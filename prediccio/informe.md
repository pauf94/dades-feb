# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **36872** (de 289 partits). Tirs clutch: **1329**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 25508 · tirs d'avaluació: 11364

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6645 | 0.2358 | -4.12% |
| % de la lliga per zona | 0.6382 | 0.2232 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6547 | 0.2271 | -2.59% |
| **Model** | 0.6236 | 0.2164 | +2.28% |

Millora del model sobre el % de lliga per zona: 0.0146 de log-loss per tir (IC95% per bootstrap de partits: 0.0105 a 0.0188; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6236
- Model original (sense distància ni context de jugada): 0.6373
- Sense rival: 0.6237
- Sense moment: 0.6236
- Sense jugadora: 0.6247
- Sense distància exacta: 0.6303
- Sense segona oportunitat: 0.6243
- Sense temps de possessió: 0.6240
- Sense contraatac després de robatori: 0.6247

Només jugadores amb ≥60 tirs a l'entrenament (3482 tirs d'avaluació): lliga 0.6428 · jugadora crua 0.6690 · model 0.6226

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 3070 | 0.6522 | 0.6583 | 0.6343 |
| challenge | 2915 | 0.6479 | 0.6635 | 0.6275 |
| lf2a | 2716 | 0.6249 | 0.6473 | 0.6142 |
| lf2b | 2663 | 0.6250 | 0.6484 | 0.6167 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.3% | 24.7% | 1136 |
| 25.2% | 28.4% | 1139 |
| 27.3% | 28.2% | 1139 |
| 29.2% | 29.5% | 1130 |
| 31.3% | 28.8% | 1135 |
| 34.1% | 33.7% | 1132 |
| 38.7% | 39.0% | 1123 |
| 46.1% | 43.7% | 1141 |
| 54.7% | 53.4% | 1147 |
| 68.6% | 71.1% | 1142 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'riv': 300, 'rivz': 300, 'mom': 100}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 9733 | +0.5 pp (-1.1 a +2.2) | -0.2 pp |
| Q2 | 9275 | -0.3 pp (-1.9 a +1.4) | +0.4 pp |
| Q3 | 8823 | +0.5 pp (-1.1 a +2.2) | +0.2 pp |
| Q4 | 7681 | +0.3 pp (-1.3 a +2.0) | +0.9 pp |
| Prorroga | 31 | -0.4 pp (-3.5 a +2.7) | -0.6 pp |
| Clutch | 1329 | -0.8 pp (-2.9 a +1.2) | -0.9 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +4.1 | +19.2 | +22.7 | +18.1 |
| Contraatac després de robatori (s'hi suma transició) | +21.6 | +12.1 | +13.7 | +13.2 |
| Transició (0-7 s de possessió) | +7.3 | +7.3 | +0.1 | +0.6 |
| 15-20 s de possessió | -5.1 | -3.0 | -2.0 | -1.1 |
| 21 s o més de possessió | -10.8 | -9.4 | -7.7 | -3.3 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×grup de zona (≥40 tirs): -2.7 a +2.9 pp · rival×grup de zona: -2.0 a +1.6 pp
- **challenge** · jugadora×grup de zona (≥40 tirs): -2.1 a +2.9 pp · rival×grup de zona: -0.8 a +0.6 pp
- **lf2a** · jugadora×grup de zona (≥40 tirs): -2.4 a +2.9 pp · rival×grup de zona: -1.1 a +1.6 pp
- **lf2b** · jugadora×grup de zona (≥40 tirs): -2.3 a +2.7 pp · rival×grup de zona: -1.5 a +1.1 pp
