WITH deduped_customers AS (
    SELECT
        customer_id
        , email_address
    FROM {{ ref('stg_checkout_orders') }}
    WHERE customer_id IS NOT NULL
    QUALIFY ROW_NUMBER() OVER(
        PARTITION BY customer_id
        ORDER BY IF(email_address IS NULL , 1, 0) ASC, order_timestamp DESC
    ) = 1
)
, real_customers AS (
    SELECT 
        FARM_FINGERPRINT(customer_id) AS customer_key
        , customer_id
        , email_address
        , FALSE AS is_guest
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM deduped_customers
)
, unknown_customer AS (
    SELECT
        CAST(-1 AS INT64) AS customer_key
        , '-1' AS customer_id
        , CAST(NULL AS STRING) AS email_address
        , TRUE AS is_guest
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
)
, final_customers AS (
    SELECT * FROM real_customers
    UNION ALL
    SELECT * FROM unknown_customer
)

SELECT * FROM final_customers