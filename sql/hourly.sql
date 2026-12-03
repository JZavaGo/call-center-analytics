SELECT
    CAST(strftime('%H', call_start) AS INTEGER)                          AS hour,
    ROUND(1.0 * COUNT(*) / (SELECT COUNT(DISTINCT date(call_start))
                            FROM calls), 1)                              AS avg_offered,
    ROUND(AVG(status = 'abandoned'), 4)                                  AS abandon_rate,
    ROUND(AVG(status = 'answered' AND wait_sec <= :threshold), 4)        AS service_level,
    ROUND(AVG(CASE WHEN status = 'answered' THEN wait_sec END), 1)       AS asa_sec
FROM calls
GROUP BY hour
ORDER BY hour;
