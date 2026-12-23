WITH stg_products AS (
    SELECT *
    FROM {{ ref('stg_products') }}
)
, real_products AS (
    SELECT
        FARM_FINGERPRINT(product_id) AS product_key
        , product_id
        , product_name
        , category_name
        , original_price
        , discount_percent
        , discount_price
        , currency_code
        , product_description
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM stg_products
)
, unknown_product AS (
    SELECT
        CAST(-1 AS INT64) AS product_key
        , '-1' AS product_id
        , 'Unknown' AS product_name
        , 'Unknown' AS category_name
        , CAST(NULL AS NUMERIC) AS original_price
        , CAST(NULL AS NUMERIC) AS discount_percent
        , CAST(NULL AS NUMERIC) AS discount_price
        , 'Unknown' AS currency_code
        , CAST(NULL AS STRING) AS product_description
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
) 
, final_products AS(
    SELECT * FROM real_products
    UNION ALL
    SELECT * FROM unknown_product
)

SELECT * FROM final_products
