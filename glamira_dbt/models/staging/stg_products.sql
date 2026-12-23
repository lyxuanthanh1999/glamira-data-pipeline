
WITH source_data AS(
    SELECT
        TRIM(product_id) AS product_id
        , TRIM(product_name) AS product_name
        , TRIM(category) AS category_name
        , CAST(original_price AS NUMERIC) AS original_price
        , CAST(discounted_price AS NUMERIC) AS discount_price
        , CAST(discount_percent AS NUMERIC) AS discount_percent
        , TRIM(currency) AS currency_code
        , description AS product_description
    FROM {{source('raw_glamira', 'raw_products')}}
    WHERE product_id IS NOT NULL AND TRIM(product_id) != ''
)

SELECT product_id
    , product_name
    , category_name
    , original_price
    , discount_price
    , discount_percent
    , currency_code
    , product_description
FROM source_data
  

