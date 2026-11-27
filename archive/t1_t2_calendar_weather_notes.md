# T1/T2 Calendar and Weather Results

## Pickup 1d
- T1-basic MAE/WAPE: 28.0927 / 10.1378
- Raw weather improves MAE by 0.40% vs T1-basic.
- Binary weather improves MAE by 2.07% vs T1-basic.
- Official-calendar + binary changes MAE by -0.44% vs T1-basic.

## Pickup 1w
- T1-basic MAE/WAPE: 366.0904 / 19.5774
- Raw weather improves MAE by 6.78% vs T1-basic.
- Binary weather improves MAE by 12.19% vs T1-basic.
- Official-calendar + binary changes MAE by -33.86% vs T1-basic.

## Interpretation
- Binary weather is the strongest T2 representation in both checked horizons.
- The 1-week horizon shows a much larger weather gain than the 1-day horizon.
- Official holiday features are unstable here and should be a robustness block.