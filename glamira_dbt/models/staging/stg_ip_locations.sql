
WITH source_data AS(
    SELECT
        TRIM(ip) AS ip_address
        ,COALESCE(NULLIF(NULLIF(TRIM(country_code),''),'-'),'Unknown') AS country_code
        ,COALESCE(NULLIF(NULLIF(TRIM(country_name),''),'-'),'Unknown') AS country_name
        ,COALESCE(NULLIF(NULLIF(TRIM(region_name),''),'-'),'Unknown') AS region_name
        ,COALESCE(NULLIF(NULLIF(TRIM(city_name),''),'-'),'Unknown') AS city_name
    FROM {{source('raw_glamira','raw_ip_locations')}}
    WHERE ip IS NOT NULL AND TRIM(ip) != ''
)
SELECT ip_address
    , country_code
    , country_name
    , region_name
    , city_name
FROM source_data