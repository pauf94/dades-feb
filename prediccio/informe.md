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
| **Model** | 0.6371 | 0.2226 | +0.17% |

Millora del model sobre el % de lliga per zona: 0.0011 de log-loss per tir (IC95% per bootstrap de partits: 0.0001 a 0.0022; P(millora > 0) = 0.984).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6371
- Sense rival: 0.6371
- Sense moment: 0.6371
- Sense jugadora: 0.6382
- Només jugadora: 0.6371

Només jugadores amb ≥60 tirs a l'entrenament (3482 tirs d'avaluació): lliga 0.6428 · jugadora crua 0.6690 · model 0.6424

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 3070 | 0.6522 | 0.6583 | 0.6490 |
| challenge | 2915 | 0.6479 | 0.6635 | 0.6482 |
| lf2a | 2716 | 0.6249 | 0.6473 | 0.6238 |
| lf2b | 2663 | 0.6250 | 0.6484 | 0.6250 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 23.2% | 27.8% | 1133 |
| 26.7% | 27.7% | 1141 |
| 28.5% | 29.7% | 1133 |
| 30.0% | 29.9% | 1136 |
| 31.6% | 30.6% | 1130 |
| 33.5% | 32.5% | 1134 |
| 38.5% | 37.4% | 1136 |
| 49.7% | 51.9% | 1144 |
| 54.6% | 53.4% | 1136 |
| 58.8% | 59.6% | 1140 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 30, 'jugz': 100, 'riv': 300, 'rivz': 300, 'mom': 100}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 9733 | +1.0 pp (-0.6 a +2.6) | +0.2 pp |
| Q2 | 9275 | -0.1 pp (-1.8 a +1.5) | +0.5 pp |
| Q3 | 8823 | +0.5 pp (-1.1 a +2.1) | +0.3 pp |
| Q4 | 7681 | +0.0 pp (-1.6 a +1.7) | +0.8 pp |
| Prorroga | 31 | -0.5 pp (-3.6 a +2.6) | -0.7 pp |
| Clutch | 1329 | -1.0 pp (-3.0 a +1.0) | -1.2 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×grup de zona (≥40 tirs): -4.4 a +4.1 pp · rival×grup de zona: -1.9 a +1.4 pp
- **challenge** · jugadora×grup de zona (≥40 tirs): -2.8 a +3.5 pp · rival×grup de zona: -0.8 a +0.7 pp
- **lf2a** · jugadora×grup de zona (≥40 tirs): -3.1 a +4.5 pp · rival×grup de zona: -1.1 a +1.9 pp
- **lf2b** · jugadora×grup de zona (≥40 tirs): -3.3 a +3.7 pp · rival×grup de zona: -1.1 a +0.9 pp
