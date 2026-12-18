import duckdb

rows = duckdb.sql("""
    SELECT a.colour_group_name, count(*) AS sold
    FROM 'data/processed/transactions_train.parquet' AS t
    JOIN 'data/processed/articles.parquet' AS a
      ON t.article_id = a.article_id
    GROUP BY a.colour_group_name
    ORDER BY sold DESC
    LIMIT 5
""").fetchall()

for row in rows:
    print(row)