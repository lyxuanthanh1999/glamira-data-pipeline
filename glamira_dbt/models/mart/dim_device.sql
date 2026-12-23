WITH distinct_devices AS (
    SELECT DISTINCT
        COALESCE(device_id, 'Unknown') AS device_id
        , COALESCE(user_agent, 'Unknown') AS user_agent
    FROM {{ ref('stg_checkout_orders') }}
    WHERE device_id IS NOT NULL
        OR user_agent IS NOT NULL
)
, real_devices AS (
    SELECT 
        FARM_FINGERPRINT(CONCAT(device_id, '|', user_agent)) AS device_key
        , device_id
        , user_agent
        , CASE 
            WHEN user_agent = 'Unknown' THEN 'Unknown'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'ipad|tablet') THEN 'Tablet'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'mobile|android|iphone') THEN 'Mobile'
            ELSE 'Desktop'
        END AS device_type
        , CASE 
            WHEN user_agent = 'Unknown' THEN 'Unknown'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'edg/|edge') THEN 'Edge'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'opr/|opera') THEN 'Opera'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'chrome|crios') THEN 'Chrome'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'firefox|fxios') THEN 'Firefox'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'safari') THEN 'Safari'
            ELSE 'Other'
        END AS browser_name
        , CASE
            WHEN user_agent = 'Unknown' THEN 'Unknown'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'windows') THEN 'Windows'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'android') THEN 'Android'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'iphone|ipad|ipod') THEN 'iOS'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'mac os|macintosh') THEN 'macOS'
            WHEN REGEXP_CONTAINS(LOWER(user_agent), r'linux') THEN 'Linux'
            ELSE 'Other'
        END AS os_name
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM distinct_devices
)
, unknown_device AS (
    SELECT 
        CAST(-1 AS INT64) AS device_key
        , '-1' AS device_id
        , 'Unknown' AS user_agent
        , 'Unknown' AS device_type
        , 'Unknown' AS browser_name
        , 'Unknown' AS os_name
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
)
, final_devices AS (
    SELECT * FROM real_devices
    UNION ALL
    SELECT * FROM unknown_device
)
SELECT * FROM final_devices