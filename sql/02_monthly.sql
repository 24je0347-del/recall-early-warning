-- Monthly complaint counts with the quiet months filled in as zero.
-- Without the zeros the "normal level" would be badly overestimated.
CREATE OR REPLACE TABLE monthly AS
WITH bounds AS (SELECT max(month) AS last_month FROM complaints),
groups AS (
    SELECT DISTINCT make, model, model_year, system FROM complaints
    UNION
    SELECT DISTINCT make, model, model_year, system FROM recalls
),
grid AS (
    SELECT g.*, CAST(t.m AS DATE) AS month
    FROM groups g, bounds b,
         generate_series(make_date(g.model_year - 2, 1, 1),
                         b.last_month, INTERVAL 1 MONTH) AS t(m)
),
counts AS (
    SELECT make, model, model_year, system, month, count(*) AS n
    FROM complaints GROUP BY ALL
)
SELECT grid.*, coalesce(counts.n, 0) AS n
FROM grid LEFT JOIN counts USING (make, model, model_year, system, month);

-- Baseline uses ONLY earlier months, so there is no peeking into the future.
CREATE OR REPLACE TABLE scored AS
SELECT *,
       avg(n)        OVER w AS base_mean,
       stddev_pop(n) OVER w AS base_std,
       count(*)      OVER w AS base_len
FROM monthly
WINDOW w AS (PARTITION BY make, model, model_year, system ORDER BY month
             ROWS BETWEEN {baseline} PRECEDING AND 1 PRECEDING);
