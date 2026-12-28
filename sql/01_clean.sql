-- NHTSA component strings look like "SERVICE BRAKES, HYDRAULIC:PEDAL".
-- Keep the top-level system, and merge spellings that mean the same thing.
CREATE OR REPLACE MACRO system_of(c) AS
    CASE
        WHEN upper(c) LIKE 'FUEL%'          THEN 'FUEL SYSTEM'
        WHEN upper(c) LIKE 'ENGINE%'        THEN 'ENGINE'
        WHEN upper(c) LIKE 'SERVICE BRAKE%' THEN 'SERVICE BRAKES'
        ELSE trim(split_part(split_part(upper(c), ':', 1), ',', 1))
    END;

-- One row per complaint per system (the raw file can repeat a complaint).
CREATE OR REPLACE TABLE complaints AS
SELECT
    odino,
    upper(trim(make))                AS make,
    upper(trim(model))               AS model,
    CAST(model_year AS INTEGER)      AS model_year,
    system_of(component)             AS system,
    date_trunc('month', try_strptime(received, '%Y%m%d'))::DATE AS month,
    bool_or(crash = 'Y')             AS crash,
    bool_or(fire = 'Y')              AS fire,
    any_value(upper(description))    AS description
FROM complaints_raw
WHERE try_strptime(received, '%Y%m%d') IS NOT NULL
  AND make IS NOT NULL AND model IS NOT NULL AND component IS NOT NULL
  AND system_of(component) NOT IN ('UNKNOWN OR OTHER', 'OTHER')
GROUP BY ALL;

-- One row per vehicle + system + month that had a recall.
CREATE OR REPLACE TABLE recalls AS
SELECT
    upper(trim(make))                AS make,
    upper(trim(model))               AS model,
    CAST(model_year AS INTEGER)      AS model_year,
    system_of(component)             AS system,
    date_trunc('month', try_strptime(received, '%Y%m%d'))::DATE AS month,
    count(DISTINCT campno)           AS campaigns
FROM recalls_raw
WHERE try_strptime(received, '%Y%m%d') IS NOT NULL
  AND make IS NOT NULL AND model IS NOT NULL AND component IS NOT NULL
GROUP BY ALL;
