WITH daily AS (
    SELECT
        date(call_start)                                                 AS day,
        COUNT(*)                                                         AS offered,
        SUM(status = 'answered')                                         AS answered,
        ROUND(AVG(status = 'abandoned'), 4)                              AS abandon_rate,
        ROUND(AVG(status = 'answered' AND wait_sec <= :threshold), 4)    AS service_level,
        ROUND(AVG(CASE WHEN status = 'answered' THEN wait_sec END), 1)   AS asa_sec,
        ROUND(AVG(CASE WHEN status = 'answered'
                       THEN talk_sec + hold_sec + wrap_sec END), 1)      AS aht_sec,
        ROUND(AVG(csat), 2)                                              AS csat_avg
    FROM calls
    GROUP BY day
)
SELECT
    day,
    substr('SunMonTueWedThuFriSat', 1 + 3 * strftime('%w', day), 3)      AS weekday,
    offered,
    ROUND(AVG(offered) OVER (
        ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1)       AS offered_7d_avg,
    answered,
    abandon_rate,
    service_level,
    asa_sec,
    aht_sec,
    csat_avg
FROM daily
ORDER BY day;
