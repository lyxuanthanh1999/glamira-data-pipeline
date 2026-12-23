WITH distinct_stores AS (
    SELECT DISTINCT store_id 
    FROM {{ ref('stg_checkout_orders') }} 
    WHERE store_id IS NOT NULL
),
real_stores AS (
    SELECT 
    FARM_FINGERPRINT(store_id) AS store_key
    , store_id
    , CONCAT('Store ',store_id) AS store_name
    , 'Unknown' AS store_country
    , FALSE AS  is_delete
    , CURRENT_DATE() AS inserted_date
    , SESSION_USER() AS inserted_user
    , CURRENT_DATE() AS updated_date
    , SESSION_USER() AS updated_user
    FROM distinct_stores
)
, unknown_store AS (
    SELECT
        CAST(-1 AS INT64) AS store_key
        , '-1' AS store_id
        , 'Unknown' AS store_name
        , 'Unknown' AS store_country
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
)
, final_stores AS (
    SELECT * FROM real_stores
    UNION ALL
    SELECT * FROM unknown_store
)

SELECT * FROM final_stores