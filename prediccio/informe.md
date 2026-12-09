# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **37130** (de 291 partits). Tirs clutch: **1341**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 25766 · tirs d'avaluació: 11364

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6645 | 0.2358 | -4.12% |
| % de la lliga per zona | 0.6382 | 0.2232 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6549 | 0.2272 | -2.61% |
| **Model** | 0.6239 | 0.2165 | +2.24% |

Millora del model sobre el % de lliga per zona: 0.0143 de log-loss per tir (IC95% per bootstrap de partits: 0.0102 a 0.0184; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6239
- Model original (sense distància ni context de jugada): 0.6372
- Sense rival: 0.6240
- Sense moment: 0.6238
- Sense jugadora: 0.6251
- Sense distància exacta: 0.6302
- Sense segona oportunitat: 0.6247
- Sense temps de possessió: 0.6244
- Sense contraatac després de robatori: 0.6251

Només jugadores amb ≥60 tirs a l'entrenament (3656 tirs d'avaluació): lliga 0.6439 · jugadora crua 0.6704 · model 0.6252

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 3070 | 0.6522 | 0.6583 | 0.6347 |
| challenge | 2915 | 0.6479 | 0.6635 | 0.6273 |
| lf2a | 2716 | 0.6249 | 0.6473 | 0.6151 |
| lf2b | 2663 | 0.6250 | 0.6492 | 0.6169 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.4% | 25.0% | 1134 |
| 25.3% | 28.0% | 1139 |
| 27.4% | 28.8% | 1138 |
| 29.3% | 28.9% | 1134 |
| 31.4% | 30.0% | 1131 |
| 34.2% | 32.4% | 1131 |
| 38.7% | 39.7% | 1129 |
| 46.0% | 42.6% | 1142 |
| 54.8% | 53.9% | 1143 |
| 68.6% | 71.0% | 1143 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 9798 | +0.5 pp (-1.1 a +2.2) | -0.0 pp |
| Q2 | 9346 | -0.2 pp (-1.8 a +1.4) | +0.5 pp |
| Q3 | 8884 | +0.5 pp (-1.1 a +2.2) | +0.2 pp |
| Q4 | 7730 | +0.3 pp (-1.3 a +2.0) | +0.8 pp |
| Prorroga | 31 | -0.4 pp (-3.5 a +2.7) | -0.6 pp |
| Clutch | 1341 | -0.9 pp (-3.0 a +1.1) | -1.0 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +2.7 | +17.4 | +19.4 | +14.9 |
| Contraatac després de robatori (s'hi suma transició) | +20.8 | +10.8 | +10.4 | +12.0 |
| Transició (0-7 s de possessió) | +7.9 | +8.0 | +2.7 | +1.1 |
| 15-20 s de possessió | -5.1 | -3.0 | -1.8 | -1.2 |
| 21 s o més de possessió | -10.5 | -9.3 | -7.1 | -3.4 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.1 a +3.1 pp · rival×grup de zona: -2.0 a +1.6 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.5 a +3.2 pp · rival×grup de zona: -0.8 a +0.7 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.7 a +3.2 pp · rival×grup de zona: -1.1 a +1.6 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.6 a +3.3 pp · rival×grup de zona: -1.5 a +1.1 pp
