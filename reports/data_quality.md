# Data quality report

Written by `python -m ml.prepare.checks`. Do not edit by hand.

**Result: PASS**

## Rows
| Table | Rows |
|---|---|
| articles | 105,542 |
| customers | 1,371,980 |
| transactions_train | 31,788,324 |

## Rules that stop the run
| Rule | Bad rows | Status |
|---|---|---|
| Empty required values | 0 | ok |
| Duplicate article_id | 0 | ok |
| Duplicate customer_id | 0 | ok |
| Unknown article_id in purchases | 0 | ok |
| Unknown customer_id in purchases | 0 | ok |
| Dates outside 2018-09-20 to 2020-09-22 | 0 | ok |
| Price of zero or less | 0 | ok |
| Unknown sales channel | 0 | ok |

## Allowed, but good to know
| Finding | Rows | Status |
|---|---|---|
| Repeated purchase rows | 2,974,905 | info |

## Missing values
| Table | Column | Empty rows | Share |
|---|---|---|---|
| articles | detail_desc | 416 | 0.4% |
| customers | FN | 895,050 | 65.2% |
| customers | Active | 907,576 | 66.2% |
| customers | club_member_status | 6,062 | 0.4% |
| customers | fashion_news_frequency | 16,009 | 1.2% |
| customers | age | 15,861 | 1.2% |

## Date range
Purchases run from 2018-09-20 to 2020-09-22, on 734 different days.
