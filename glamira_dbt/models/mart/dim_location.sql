WITH distinct_locations AS (
    SELECT DISTINCT country_code, country_name, region_name, city_name
    FROM {{ ref('stg_ip_locations') }}
    WHERE NOT (
        country_code = 'Unknown'
        AND country_name = 'Unknown'
        AND region_name = 'Unknown'
        AND city_name = 'Unknown'
    )
),
real_locations AS (
    SELECT 
    FARM_FINGERPRINT(
        CONCAT(country_code,'|',country_name,'|',region_name,'|',city_name)
    ) AS location_key
    , country_code
        , country_name
        , region_name
        , city_name
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
    FROM distinct_locations
)
, unknown_location AS (
    SELECT
        CAST(-1 AS INT64) AS location_key
        , 'Unknown' AS country_code
        , 'Unknown' AS country_name
        , 'Unknown' AS region_name
        , 'Unknown' AS city_name
        , FALSE AS is_delete
        , CURRENT_DATE() AS inserted_date
        , SESSION_USER() AS inserted_user
        , CURRENT_DATE() AS updated_date
        , SESSION_USER() AS updated_user
)
SELECT * FROM real_locations
UNION ALL
SELECT * FROM unknown_location