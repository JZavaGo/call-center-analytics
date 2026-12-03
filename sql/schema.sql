DROP VIEW IF EXISTS answered_calls;
DROP TABLE IF EXISTS calls;
DROP TABLE IF EXISTS agents;

CREATE TABLE agents (
    agent_id    TEXT PRIMARY KEY,
    agent_name  TEXT NOT NULL,
    team        TEXT NOT NULL,
    hire_date   TEXT
);

CREATE TABLE calls (
    call_id     TEXT PRIMARY KEY,
    call_start  TEXT NOT NULL,
    queue       TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('answered', 'abandoned')),
    agent_id    TEXT REFERENCES agents (agent_id),
    wait_sec    INTEGER NOT NULL CHECK (wait_sec >= 0),
    talk_sec    INTEGER NOT NULL DEFAULT 0,
    hold_sec    INTEGER NOT NULL DEFAULT 0,
    wrap_sec    INTEGER NOT NULL DEFAULT 0,
    fcr         INTEGER CHECK (fcr IN (0, 1)),
    csat        INTEGER CHECK (csat BETWEEN 1 AND 5)
);

CREATE INDEX idx_calls_start ON calls (call_start);
CREATE INDEX idx_calls_agent ON calls (agent_id);

CREATE VIEW answered_calls AS
SELECT
    *,
    talk_sec + hold_sec + wrap_sec AS handle_sec
FROM calls
WHERE status = 'answered';
