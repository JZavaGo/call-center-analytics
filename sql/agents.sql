WITH per_agent AS (
    SELECT
        a.agent_id,
        a.agent_name,
        a.team,
        COUNT(c.call_id)                AS calls,
        ROUND(AVG(c.handle_sec), 1)     AS aht_sec,
        ROUND(AVG(c.hold_sec), 1)       AS avg_hold_sec,
        ROUND(AVG(c.fcr), 4)            AS fcr_rate,
        ROUND(AVG(c.csat), 2)           AS csat_avg,
        COUNT(c.csat)                   AS surveys
    FROM agents a
    LEFT JOIN answered_calls c ON c.agent_id = a.agent_id
    GROUP BY a.agent_id, a.agent_name, a.team
)
SELECT
    RANK() OVER (ORDER BY csat_avg DESC, fcr_rate DESC)                  AS rank,
    agent_id,
    agent_name,
    team,
    calls,
    aht_sec,
    ROUND(aht_sec - AVG(aht_sec) OVER (PARTITION BY team), 1)            AS aht_vs_team,
    avg_hold_sec,
    fcr_rate,
    csat_avg,
    surveys
FROM per_agent
ORDER BY rank;
