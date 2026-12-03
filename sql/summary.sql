SELECT
    MIN(date(call_start))                                                AS first_day,
    MAX(date(call_start))                                                AS last_day,
    COUNT(*)                                                             AS offered,
    SUM(status = 'answered')                                             AS answered,
    SUM(status = 'abandoned')                                            AS abandoned,
    ROUND(AVG(status = 'abandoned'), 4)                                  AS abandon_rate,
    ROUND(AVG(status = 'answered' AND wait_sec <= :threshold), 4)        AS service_level,
    ROUND(AVG(CASE WHEN status = 'answered' THEN wait_sec END), 1)       AS asa_sec,
    ROUND(AVG(CASE WHEN status = 'answered'
                   THEN talk_sec + hold_sec + wrap_sec END), 1)          AS aht_sec,
    ROUND(AVG(fcr), 4)                                                   AS fcr_rate,
    ROUND(AVG(csat), 2)                                                  AS csat_avg,
    ROUND(AVG(csat >= 4), 4)                                             AS csat_top2,
    COUNT(csat)                                                          AS surveys
FROM calls;
