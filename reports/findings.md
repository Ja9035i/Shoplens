# What the data tells us

Measured by `notebooks/01_explore.ipynb` on the full H&M data (2018-09-20 to 2020-09-22).
Queries and charts are in the notebook. "Items" means rows in the purchase table: one row is one item bought.

## 1. Sales change with the season
- June was the busiest month in both years: 1,906,202 items in June 2019 and 1,764,507 in June 2020.
- The quietest full month was February 2020, with 1,001,859 items.
- September 2018 and September 2020 are only partly in the data, so they are left out.

**For the recommender:** what sold in another season is a weak guide to what sells now.
The data shows the pattern, not its cause.

## 2. A few products make up most sales
| Best-selling share of products | Share of all items |
|---|---|
| 1% | 18.6% |
| 5% | 44.0% |
| 10% | 60.7% |
| 20% | 79.1% |
| 50% | 96.8% |

**For the recommender:** suggesting popular items should work fairly well, so it is the baseline to beat.
The less popular half of the products has only 3.2% of the sales, so there is little to learn about each of them.

## 3. Many customers have little history
| Items bought in two years | Customers | Share of buyers |
|---|---|---|
| 1 | 131,514 | 9.7% |
| 2 to 5 | 369,844 | 27.1% |
| 6 to 20 | 437,746 | 32.1% |
| 21 to 100 | 367,061 | 26.9% |
| over 100 | 56,116 | 4.1% |

Another 9,699 customers in the list never bought anything.

**For the recommender:** 36.8% of buyers have 5 items or fewer, so it needs a good answer for people it
knows little about (the "cold start" problem).

## 4. Best sellers change quickly
Average number of a week's top 100 products that were also in the top 100 earlier:

| Weeks earlier | Also in the top 100 |
|---|---|
| 1 | 54.0 |
| 2 | 38.7 |
| 4 | 26.8 |
| 8 | 16.2 |
| 12 | 10.7 |

**For the recommender:** use recent sales. On average, a top-100 list from four weeks ago shares only about
a quarter of its products with the current one.

## 5. Age groups buy differently
Share of each age group's items, for the three largest sections:

| Section | 16-24 | 25-34 | 35-44 | 45-54 | 55+ |
|---|---|---|---|---|---|
| Ladieswear | 33.4% | 41.4% | 40.6% | 42.4% | 53.2% |
| Divided | 29.1% | 21.8% | 19.7% | 21.1% | 17.6% |
| Lingeries/Tights | 21.6% | 19.0% | 15.3% | 15.3% | 11.8% |

The four children and baby sections together are 10.3% of items for ages 35-44 and 1.3% for ages 16-24.
Customers with no age are left out.

**For the recommender:** age is likely a useful input, above all for customers with little history.
