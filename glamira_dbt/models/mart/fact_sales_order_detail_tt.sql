{{
    config(
        materialized = 'table'
        , partition_by = {
            "field": "order_timestamp"
            , "data_type": "timestamp"
            , "granularity": "day"
        }
        , cluster_by = ["store_key", "product_key", "location_key"]
    )
}}

WITH orders AS (
    SELECT *
    FROM {{ ref('stg_checkout_orders') }}
)
, ip_location_map AS (
    SELECT 
        ip.ip_address
        , loc.location_key
    FROM  {{ ref('stg_ip_locations') }} AS ip
    LEFT JOIN {{ ref('dim_location') }} AS loc 
        ON ip.country_code = loc.country_code
        AND ip.country_name = loc.country_name
        AND ip.region_name = loc.region_name
        AND ip.city_name = loc.city_name
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY ip.ip_address
        ORDER BY IF(loc.location_key IS NULL OR loc.location_key = -1, 1, 0) ASC
    ) = 1
)
, joined_fact AS (
    SELECT 
        FARM_FINGERPRINT(
            CONCAT(
                o.order_id
                , '|'
                , CAST(COALESCE(p.product_key, -1) AS STRING)
                , '|'
                , CAST(o.line_number AS STRING)
            )
        ) AS sk_order_detail_key
        , o.order_id
        , o.line_number

        , dt.date_key AS order_date_key
        , COALESCE(p.product_key, -1) AS product_key
        , COALESCE(cust.customer_key, -1) AS customer_key
        , COALESCE(loc.location_key, -1) AS location_key
        , COALESCE(cur.currency_key, -1) AS currency_key
        , COALESCE(st.store_key, -1) AS store_key
        , COALESCE(dev.device_key, -1) AS device_key

        , ROUND(o.quantity * o.sale_price, 2) AS line_total
        , fx.exchange_rate_usd
        , ROUND(o.sale_price * fx.exchange_rate_usd, 2) AS sale_price_usd
        , ROUND(o.quantity * o.sale_price * fx.exchange_rate_usd, 2) AS line_total_usd

        , o.order_timestamp
        , o.local_time
        , o.ip_address
        , o.quantity
        , o.sale_price

        , o.is_paypal
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM orders AS o
    INNER JOIN {{ ref('dim_date') }} AS dt
        ON o.order_date = dt.full_date
    LEFT JOIN {{ ref('dim_product') }} AS p
        ON o.product_id = p.product_id
        AND p.product_key != -1
    LEFT JOIN {{ ref('dim_customer') }} AS cust
        ON o.customer_id = cust.customer_id
        AND cust.customer_key != -1
    LEFT JOIN ip_location_map AS loc
        ON o.ip_address = loc.ip_address
    LEFT JOIN {{ ref('dim_currency') }} AS cur
        ON o.currency_code = cur.currency_code
    LEFT JOIN {{ ref('dim_store') }} AS st
        ON o.store_id = st.store_id
        AND st.store_key != -1
    LEFT JOIN {{ ref('dim_device') }} AS dev
        ON COALESCE(o.device_id, 'Unknown') = dev.device_id
        AND COALESCE(o.user_agent, 'Unknown') = dev.user_agent
        AND dev.device_key != -1
    LEFT JOIN {{ ref('fact_exchange_rate_pd') }} AS fx
        ON cur.currency_key = fx.currency_key
        AND dt.date_key = fx.exchange_date_key
)

SELECT *
FROM joined_fact