WITH deduped_orders AS(
    -- lọc checkout_success bpr trùng order_id
    SELECT *
    FROM {{ ref('stg_summary_nested') }}
    WHERE collection = 'checkout_success' 
    AND order_id IS NOT NULL 
    AND TRIM(order_id) != ''
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY TRIM(order_id)
        ORDER BY time_stamp ASC
    ) = 1
),
-- Kiểm tra thay thế undenfied hoặc Unknown (để chung 1 dạng) hay vì chuỗi rỗng
unnested_items AS (
    SELECT TRIM(order_id) AS order_id
    , item_idx + 1 AS line_number
    , TIMESTAMP_SECONDS(time_stamp) AS order_timestamp
    , DATE(TIMESTAMP_SECONDS(time_stamp)) AS order_date
    , CASE WHEN local_time IS NULL OR LOWER(TRIM(local_time)) IN  ('', 'undefined', 'null', '-') THEN NULL
            ELSE PARSE_DATETIME('%Y-%m-%d %H:%M:%S', TRIM(local_time))
    END AS local_time

    , CASE
            WHEN user_id_db IS NULL OR LOWER(TRIM(user_id_db)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(user_id_db)
    END AS customer_id

    , CASE
            WHEN email_address IS NULL OR LOWER(TRIM(email_address)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE LOWER(TRIM(email_address))
    END AS email_address
    
    , CASE
            WHEN ip IS NULL OR LOWER(TRIM(ip)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(ip)
    END AS ip_address

    , CASE
            WHEN store_id IS NULL OR LOWER(TRIM(store_id)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(store_id)
    END AS store_id

    , CASE
            WHEN device_id IS NULL OR LOWER(TRIM(device_id)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(device_id)
    END AS device_id

    , CASE
            WHEN user_agent IS NULL OR LOWER(TRIM(user_agent)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(user_agent)
    END AS user_agent

    , CASE LOWER(TRIM(is_paypal))
            WHEN 'true' THEN TRUE
            WHEN '1' THEN TRUE
            ELSE FALSE
    END AS is_paypal

    , CASE
            WHEN item.product_id IS NULL OR LOWER(TRIM(item.product_id)) IN ('', 'undefined', 'null', '-') THEN NULL
            ELSE TRIM(item.product_id)
    END AS product_id
    , COALESCE(CAST(NULLIF(TRIM(item.amount), '') AS INT64), 1) AS quantity
    , REPLACE(REPLACE(REPLACE(TRIM(item.price), '\u066b', '.'), "'", ''), ' ', '') AS pre_price
    , TRIM(COALESCE(NULLIF(TRIM(item.currency), ''), NULLIF(TRIM(o.currency), ''), '')) AS raw_currency
    FROM deduped_orders AS o
    CROSS JOIN UNNEST(o.cart_products) AS item WITH OFFSET AS item_idx
),
cleaned_items AS(
    SELECT 
        order_id
        , line_number
        , order_timestamp
        , order_date
        , local_time
        , customer_id
        , email_address
        , ip_address
        , store_id
        , device_id
        , user_agent
        , is_paypal
        , product_id
        , quantity
        
        , CAST(
            NULLIF(
                CASE 
                    WHEN REGEXP_CONTAINS(pre_price,r',\d{1,2}$')
                        THEN REPLACE(REPLACE(pre_price,'.',''),',','.')
                        ELSE REPLACE(pre_price, ',', '')
                END,''
            ) AS NUMERIC
        ) AS sale_price
        , CASE raw_currency
            WHEN '€' THEN 'EUR'
            WHEN '£' THEN 'GBP'
            WHEN '$' THEN 'USD'
            WHEN 'USD $' THEN 'USD'
            WHEN 'kr' THEN 'SEK'
            WHEN 'CHF' THEN 'CHF'
            WHEN 'AU $' THEN 'AUD'
            WHEN 'CAD $' THEN 'CAD'
            WHEN 'Kč' THEN 'CZK'
            WHEN 'Ft' THEN 'HUF'
            WHEN 'zł' THEN 'PLN'
            WHEN 'MXN $' THEN 'MXN'
            WHEN 'SGD $' THEN 'SGD'
            WHEN 'CLP' THEN 'CLP'
            WHEN 'лв.' THEN 'BGN'
            WHEN 'kn' THEN 'HRK'
            WHEN 'NZD $' THEN 'NZD'
            WHEN '₺' THEN 'TRY'
            WHEN 'COP $' THEN 'COP'
            WHEN 'PEN S/.' THEN 'PEN'
            WHEN '₱' THEN 'PHP'
            WHEN 'din.' THEN 'RSD'
            WHEN '₫' THEN 'VND'
            WHEN 'HKD $' THEN 'HKD'
            WHEN 'Lei' THEN 'RON'
            WHEN 'GTQ Q' THEN 'GTQ'
            WHEN 'CRC ₡' THEN 'CRC'
            WHEN '￥' THEN 'JPY'
            WHEN '₹' THEN 'INR'
            WHEN 'UYU' THEN 'UYU'
            WHEN 'DOP $' THEN 'DOP'
            WHEN 'BOB Bs' THEN 'BOB'
            WHEN '₲' THEN 'PYG'
            WHEN 'R$' THEN 'BRL'
            WHEN 'د.ك.' THEN 'KWD'
            ELSE 'Unknown'
        END AS currency_code
    FROM unnested_items
) 
SELECT * FROM cleaned_items