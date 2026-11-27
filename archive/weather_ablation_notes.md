# Weather Ablation Summary

- `delivery-1d`: best combo `none` matched MAE from 32.6218 to 32.6218 (0.00%), RMSE from 48.4335 to 48.4335 (0.00%), filtered MAPE from 32.5120 to 32.5120 (0.00%).
- `delivery-1h`: best combo `none` matched MAE from 2.9614 to 2.9614 (0.00%), RMSE from 5.8397 to 5.8397 (0.00%), filtered MAPE from 60.3058 to 60.3058 (0.00%).
- `delivery-1w`: best combo `none` matched MAE from 223.3934 to 223.3934 (0.00%), RMSE from 332.1818 to 332.1818 (0.00%), filtered MAPE from 123.9077 to 123.9077 (0.00%).
- `delivery-30min`: best combo `none` matched MAE from 1.5193 to 1.5193 (0.00%), RMSE from 2.8933 to 2.8933 (0.00%), filtered MAPE from 51.7385 to 51.7385 (0.00%).
- `pickup-1d`: best combo `binary` improved MAE from 28.9970 to 27.7397 (4.34%), RMSE from 51.8520 to 49.0607 (5.38%), filtered MAPE from 28.1863 to 26.0096 (7.72%).
- `pickup-1h`: best combo `binary` improved MAE from 2.2541 to 2.2416 (0.55%), RMSE from 4.6486 to 4.6353 (0.28%), filtered MAPE from 41.4919 to 41.1384 (0.85%).
- `pickup-1w`: best combo `binary` improved MAE from 382.5228 to 360.6756 (5.71%), RMSE from 554.4885 to 539.9003 (2.63%), filtered MAPE from 36.9842 to 34.7243 (6.11%).
- `pickup-30min`: best combo `none` matched MAE from 1.3154 to 1.3154 (0.00%), RMSE from 2.6037 to 2.6037 (0.00%), filtered MAPE from 42.5160 to 42.5160 (0.00%).

## Key Takeaways

- Pickup tasks improved in 3 out of 4 intervals.
- Delivery tasks improved in 0 out of 4 intervals.
- Strongest positive weather effect: `pickup-1w` with `binary` (5.71% MAE improvement).
- Weakest delivery case: `delivery-1d` where weather changed MAE by 0.00% with `none`.