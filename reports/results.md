# Results

Measured on the H&M data. Written by `python -m ml.evaluate.covisit`.

Scores are averaged over the customers who bought something in that week.

| Method | Week | Customers | MAP@12 | Recall@12 |
|---|---|---:|---:|---:|
| Best sellers of the previous 7 days | validation | 72,019 | 0.00660 | 0.02091 |
| Best sellers of the previous 7 days | test | 68,984 | 0.00875 | 0.02550 |
| Bought together (last 28 days), best sellers fill the gaps | validation | 72,019 | 0.01131 | 0.03280 |
| Bought together (last 28 days), best sellers fill the gaps | test | 68,984 | 0.01164 | 0.03417 |

Customers who had an earlier purchase to learn from:

- validation: 66,624 of 72,019 (93%)
- test: 63,412 of 68,984 (92%)
