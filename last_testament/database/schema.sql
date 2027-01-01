-- The Last Testament — portable schema (SQLite for local play, PostgreSQL in prod).
-- Deliberately avoids engine-specific types (no SERIAL / AUTOINCREMENT):
-- every primary key is supplied by the application (Telegram id / uuid),
-- and JSON documents are stored as TEXT. This keeps one schema file valid
-- on both engines. Only the DB-API placeholder differs (? vs %s).

CREATE TABLE IF NOT EXISTS players (
    telegram_id   INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    level         INTEGER NOT NULL DEFAULT 1,
    xp            INTEGER NOT NULL DEFAULT 0,
    currency      INTEGER NOT NULL DEFAULT 0,
    location      TEXT NOT NULL DEFAULT 'persia',
    data_json     TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS combat_sessions (
    session_id    TEXT PRIMARY KEY,
    player_id     INTEGER NOT NULL,
    enemy_id      TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'active',
    turn          INTEGER NOT NULL DEFAULT 0,
    data_json     TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_combat_player_status
    ON combat_sessions(player_id, status);

CREATE TABLE IF NOT EXISTS processed_callbacks (
    callback_id   TEXT PRIMARY KEY,
    telegram_id   INTEGER NOT NULL,
    action        TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

-- Exactly-once reward ledger: a combat session / group boss can pay out
-- to a given player at most once, even if Telegram re-delivers a callback.
CREATE TABLE IF NOT EXISTS reward_ledger (
    source_id     TEXT NOT NULL,
    telegram_id   INTEGER NOT NULL,
    kind          TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    PRIMARY KEY (source_id, telegram_id, kind)
);

CREATE TABLE IF NOT EXISTS group_members (
    chat_id       INTEGER NOT NULL,
    telegram_id   INTEGER NOT NULL,
    last_seen_at  TEXT NOT NULL,
    PRIMARY KEY (chat_id, telegram_id)
);

CREATE TABLE IF NOT EXISTS group_bosses (
    boss_session_id TEXT PRIMARY KEY,
    chat_id         INTEGER NOT NULL,
    enemy_id        TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'active',
    data_json       TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_group_boss_chat_status
    ON group_bosses(chat_id, status);

CREATE TABLE IF NOT EXISTS world_state (
    state_key     TEXT PRIMARY KEY,
    data_json     TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decision_log (
    id            TEXT PRIMARY KEY,
    telegram_id   INTEGER,
    chat_id       INTEGER,
    decision_key  TEXT NOT NULL,
    choice        TEXT NOT NULL,
    context_json  TEXT NOT NULL DEFAULT '{}',
    created_at    TEXT NOT NULL
);
