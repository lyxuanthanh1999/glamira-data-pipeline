WITH currency_source AS (
    SELECT
        TRIM(currency_code) AS currency_code
        , TRIM(currency_name) AS currency_name
        , TRIM(currency_symbol) AS currency_symbol
    FROM {{ ref('currency_catalog') }}
)
, real_currencies AS (
    SELECT 
        FARM_FINGERPRINT(currency_code) AS currency_key
        , currency_code
        , currency_name
        , currency_symbol
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM currency_source
)
, unknown_currency AS (
    SELECT
    CAST(-1 AS INT64) AS currency_key
        , 'Unknown' AS currency_code
        , 'Unknown' AS currency_name
        , 'Unknown' AS currency_symbol
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
)
, final_currencies AS (
    SELECT * FROM real_currencies
    UNION ALL
    SELECT * FROM unknown_currency
)
SELECT * FROM final_currencies