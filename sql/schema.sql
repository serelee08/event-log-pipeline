-- Event log schema
-- Design goal: store each event with its fields broken out into typed columns
-- (NOT a single JSON blob), so that aggregation queries can use indexes.

CREATE TABLE IF NOT EXISTS events (
    event_id    BIGINT       NOT NULL AUTO_INCREMENT,
    event_type  VARCHAR(20)  NOT NULL,              -- 'page_view' | 'purchase' | 'error'
    user_id     INT          NOT NULL,              -- which user fired the event
    session_id  CHAR(36)     NOT NULL,              -- groups events in one visit (UUID)
    page_url    VARCHAR(255) NULL,                  -- page_view / error context
    amount      DECIMAL(10,2) NULL,                 -- purchase only (KRW)
    error_code  VARCHAR(20)  NULL,                  -- error only (e.g. '500', 'TIMEOUT')
    event_time  DATETIME     NOT NULL,              -- when the event happened (event time)
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP, -- when the row was inserted (ingest time)
    PRIMARY KEY (event_id),
    KEY idx_event_type (event_type),                -- speeds up "count by type", "error ratio"
    KEY idx_user_id (user_id),                      -- speeds up "events per user"
    KEY idx_event_time (event_time)                 -- speeds up "trend by hour" range scans
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
