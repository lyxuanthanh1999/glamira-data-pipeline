WITH fact_exchange_rate_source AS (
    SELECT
        CAST(exchange_date AS DATE) AS exchange_date
        , TRIM(currency_code) AS currency_code
        , CAST(exchange_rate_usd AS NUMERIC) AS exchange_rate_usd
    FROM {{ ref('fx_rates') }}
)
, final_fact_exchange_rates AS ( 
    SELECT 
        FARM_FINGERPRINT(
            CONCAT(fx.currency_code,'|',CAST(d.date_key AS STRING))
        ) AS sk_exchange_rate_key
        , c.currency_key 
        , d.date_key AS exchange_date_key 
        , fx.exchange_rate_usd 
        , FALSE AS is_delete 
        , CURRENT_DATE() AS inserted_date 
        , SESSION_USER() AS inserted_user 
        , CURRENT_DATE() AS updated_date 
        , SESSION_USER() AS updated_user 
    FROM fact_exchange_rate_source AS fx  
    INNER JOIN {{ ref('dim_currency') }} AS c
        ON fx.currency_code = c.currency_code
    INNER JOIN {{ ref('dim_date') }} AS d
        ON fx.exchange_date = d.full_date
)

SELECT * 
FROM final_fact_exchange_rates
