{{ config(materialized='table') }}
SELECT 
    _id
    , collection
    , currency
    , current_url
    , device_id
    , email_address
    , ip
    , is_paypal
    , key_search
    , local_time
    , order_id
    , price
    , product_id
    , CASE LOWER(TRIM(recommendation))
        WHEN 'true' THEN TRUE
        WHEN 'false' THEN FALSE
    END AS recommendation
    , recommendation_clicked_position
    , recommendation_product_id
    , CAST(NULL AS STRING) AS recommendation_product_position
    , referrer_url
    , resolution
    , show_recommendation
    , store_id
    , time_stamp
    , user_agent
    , user_id_db
    , utm_medium
    , utm_source
    , viewing_product_id
    , api_version
    , cat_id
    , collect_id
    , CASE
        WHEN STARTS_WITH(TRIM(`option`), '[') THEN ARRAY(
            SELECT AS STRUCT JSON_VALUE(opt, '$.Kollektion') AS Kollektion
            , JSON_VALUE(opt, '$.alloy') AS alloy
                    , JSON_VALUE(opt, '$.category_id') AS category_id
                    , JSON_VALUE(opt, '$.diamond') AS diamond
                    , JSON_VALUE(opt, '$.finish') AS finish
                    , JSON_VALUE(opt, '$.kollektion_id') AS kollektion_id
                    , JSON_VALUE(opt, '$.option_id') AS option_id
                    , JSON_VALUE(opt, '$.option_label') AS option_label
                    , JSON_VALUE(opt, '$.pearlcolor') AS pearlcolor
                    , JSON_VALUE(opt, '$.price') AS price
                    , JSON_VALUE(opt, '$.quality') AS quality
                    , JSON_VALUE(opt, '$.quality_label') AS quality_label
                    , JSON_VALUE(opt, '$.shapediamond') AS shapediamond
                    , JSON_VALUE(opt, '$.stone') AS stone
                    , JSON_VALUE(opt, '$.value_id') AS value_id
                    , JSON_VALUE(opt, '$.value_label') AS value_label

            FROM UNNEST(JSON_EXTRACT_ARRAY(`option`)) AS opt
        )
        WHEN STARTS_WITH(TRIM(`option`), '{') THEN[
            STRUCT(
                JSON_VALUE(`option`, '$.Kollektion') AS Kollektion
                , JSON_VALUE(`option`, '$.alloy') AS alloy
                , JSON_VALUE(`option`, '$.category_id') AS category_id
                , JSON_VALUE(`option`, '$.diamond') AS diamond
                , JSON_VALUE(`option`, '$.finish') AS finish
                , JSON_VALUE(`option`, '$.kollektion_id') AS kollektion_id
                , JSON_VALUE(`option`, '$.option_id') AS option_id
                , JSON_VALUE(`option`, '$.option_label') AS option_label
                , JSON_VALUE(`option`, '$.pearlcolor') AS pearlcolor
                , JSON_VALUE(`option`, '$.price') AS price
                , JSON_VALUE(`option`, '$.quality') AS quality
                , JSON_VALUE(`option`, '$.quality_label') AS quality_label
                , JSON_VALUE(`option`, '$.shapediamond') AS shapediamond
                , JSON_VALUE(`option`, '$.stone') AS stone
                , JSON_VALUE(`option`, '$.value_id') AS value_id
                , JSON_VALUE(`option`, '$.value_label') AS value_label
            )
        ]
        ELSE [] 
    END AS `option`
    , CASE WHEN STARTS_WITH(TRIM(cart_products), '[') THEN
        ARRAY(
            SELECT AS STRUCT JSON_VALUE(cp,'$.product_id') as product_id
            , JSON_VALUE(cp, '$.amount') AS amount
            , JSON_VALUE(cp, '$.price') AS price
            , JSON_VALUE(cp, '$.currency') AS currency
            , CASE WHEN STARTS_WITH(TRIM(JSON_QUERY(cp,'$.option')), '[') THEN
                ARRAY(
                    SELECT AS STRUCT
                        JSON_VALUE(copt, '$.option_id') AS option_id
                        , JSON_VALUE(copt, '$.option_label') AS option_label
                        , JSON_VALUE(copt, '$.value_id') AS value_id
                        , JSON_VALUE(copt, '$.value_label') AS value_label
                    FROM UNNEST(JSON_EXTRACT_ARRAY(cp, '$.option')) AS copt
                )
            WHEN STARTS_WITH(TRIM(JSON_QUERY(cp,'$.option')),'{') THEN
            [STRUCT(
                JSON_VALUE(cp, '$.option.option_id') AS option_id
                , JSON_VALUE(cp, '$.option.option_label') AS option_label
                , JSON_VALUE(cp, '$.option.value_id') AS value_id
                , JSON_VALUE(cp, '$.option.value_label') AS value_label
            )]
              ELSE []
            END AS `option`
            FROM UNNEST(JSON_EXTRACT_ARRAY(cart_products)) AS cp
        )

      ELSE []
    END AS cart_products
FROM {{ source('raw_glamira', 'raw_summary') }}
