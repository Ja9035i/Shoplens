# Results

Measured on the H&M data. Written by `python -m ml.evaluate.baseline`.

Scores are averaged over the customers who bought something in that week.

| Method | Week | Customers | MAP@12 |
|---|---|---:|---:|
| Best sellers of the previous 7 days | validation | 72,019 | 0.00660 |
| Best sellers of the previous 7 days | test | 68,984 | 0.00875 |
