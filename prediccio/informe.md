# Model de probabilitat d'encert · temporada 2026

Tirs de camp al model: **49544** (de 389 partits). Tirs clutch: **1753**.

## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors

Tirs d'entrenament: 26426 · tirs d'avaluació: 23118

Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.

| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |
|---|---|---|---|
| % global de tirs (sense res) | 0.6684 | 0.2377 | -3.90% |
| % de la lliga per zona | 0.6433 | 0.2256 | +0.00% |
| % de la jugadora per zona (≥10 tirs; si no, lliga) | 0.6596 | 0.2301 | -2.54% |
| **Model** | 0.6318 | 0.2201 | +1.79% |

Millora del model sobre el % de lliga per zona: 0.0115 de log-loss per tir (IC95% per bootstrap de partits: 0.0087 a 0.0143; P(millora > 0) = 1.000).

Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):

- Model complet: 0.6318
- Model original (sense distància ni context de jugada): 0.6424
- Sense rival: 0.6321
- Sense moment: 0.6317
- Sense jugadora: 0.6325
- Sense distància exacta: 0.6366
- Sense segona oportunitat: 0.6323
- Sense temps de possessió: 0.6318
- Sense contraatac després de robatori: 0.6333

Només jugadores amb ≥60 tirs a l'entrenament (7619 tirs d'avaluació): lliga 0.6494 · jugadora crua 0.6799 · model 0.6381

Per competició (log-loss):

| Competició | Tirs | Lliga per zona | Jugadora crua | Model |
|---|---|---|---|---|
| lf | 8098 | 0.6531 | 0.6640 | 0.6394 |
| challenge | 6093 | 0.6476 | 0.6719 | 0.6355 |
| lf2a | 4479 | 0.6366 | 0.6556 | 0.6273 |
| lf2b | 4448 | 0.6261 | 0.6389 | 0.6172 |

Calibratge (desils de probabilitat predita):

| Predit | Real | Tirs |
|---|---|---|
| 21.7% | 27.3% | 2291 |
| 25.7% | 28.9% | 2317 |
| 27.9% | 28.2% | 2298 |
| 29.8% | 29.5% | 2309 |
| 31.9% | 32.1% | 2312 |
| 34.8% | 34.4% | 2302 |
| 39.8% | 37.9% | 2312 |
| 47.5% | 45.9% | 2321 |
| 56.0% | 55.5% | 2327 |
| 69.2% | 69.1% | 2329 |

Penalitzacions triades (validació J1–5 → J6–7): `{'base': 0.01, 'jug': 100, 'jugz': 30, 'jzz': 30, 'riv': 300, 'rivz': 300, 'mom': 100, 'x': 5}`

## Efecte del moment del partit (model amb totes les jornades)

Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).

| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |
|---|---|---|---|
| Q1 | 13069 | +0.4 pp (-1.2 a +2.0) | +0.6 pp |
| Q2 | 12479 | +0.1 pp (-1.4 a +1.7) | +0.6 pp |
| Q3 | 11921 | +1.0 pp (-0.6 a +2.6) | +0.6 pp |
| Q4 | 10280 | -0.1 pp (-1.7 a +1.5) | +1.1 pp |
| Prorroga | 42 | -1.1 pp (-4.2 a +2.0) | -1.4 pp |
| Clutch | 1753 | -0.4 pp (-2.4 a +1.6) | -1.3 pp |

Els efectes de moment estan centrats: s'interpreten els uns respecte dels altres.

## Efecte del context de la jugada (model amb totes les jornades)

Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). Possessió: comparat amb un tir als 8-14 s.

| Context | Sota cistella | Pintura | Mitja distància | Triple |
|---|---|---|---|---|
| Segona oportunitat (≤3 s després de rebot ofensiu) | +3.0 | +15.2 | +19.9 | +16.9 |
| Contraatac després de robatori (s'hi suma transició) | +22.1 | +15.8 | +12.8 | +12.6 |
| Transició (0-7 s de possessió) | +7.0 | +4.9 | +1.0 | +1.4 |
| 15-20 s de possessió | -5.4 | -4.8 | -1.8 | -0.8 |
| 21 s o més de possessió | -9.5 | -9.8 | -5.3 | -2.1 |

## Quant diferencia cada factor

Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:

- **lf** · jugadora×zona (≥40 tirs): -3.3 a +3.6 pp · rival×grup de zona: -2.6 a +1.7 pp
- **challenge** · jugadora×zona (≥40 tirs): -2.9 a +3.6 pp · rival×grup de zona: -0.9 a +0.9 pp
- **lf2a** · jugadora×zona (≥40 tirs): -2.8 a +3.6 pp · rival×grup de zona: -1.4 a +1.8 pp
- **lf2b** · jugadora×zona (≥40 tirs): -2.8 a +3.3 pp · rival×grup de zona: -1.7 a +1.2 pp
