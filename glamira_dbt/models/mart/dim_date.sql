WITH date_spine AS (
    SELECT full_date
    FROM UNNEST(GENERATE_DATE_ARRAY('2020-01-01', '2020-12-31')) AS full_date
)
SELECT
    CAST(FORMAT_DATE('%Y%m%d', full_date) AS INT64) AS date_key
    , full_date
    , CASE EXTRACT(DAYOFWEEK FROM full_date) 
        WHEN 1 THEN 7
        ELSE EXTRACT(DAYOFWEEK from full_date) - 1
      END AS day_of_week
    , FORMAT_DATE('%A', full_date) AS day_name
    , EXTRACT(DAYOFWEEK FROM full_date) IN (1, 7) AS is_weekend
    , EXTRACT(DAY FROM full_date) AS day_of_month
    , EXTRACT(DAYOFYEAR FROM full_date) AS day_of_year
    , EXTRACT(ISOWEEK FROM full_date) AS week_of_year
    , EXTRACT(MONTH FROM full_date) AS month_number
    , FORMAT_DATE('%B', full_date) AS month_name
    , EXTRACT(QUARTER FROM full_date) AS quarter_number
    , EXTRACT(YEAR FROM full_date) AS year_number
    , CAST(FORMAT_DATE('%Y%m', full_date) AS INT64) AS year_month
FROM date_spine