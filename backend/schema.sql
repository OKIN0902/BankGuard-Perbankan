CREATE TABLE IF NOT EXISTS transactions (
    id                 TEXT NOT NULL PRIMARY KEY
                       CHECK (length(id) > 0),
    user_id            TEXT NOT NULL
                       CHECK (length(user_id) BETWEEN 1 AND 64),
    amount             INTEGER NOT NULL
                       CHECK (amount BETWEEN 1 AND 1000000000000),
    historical_average INTEGER NOT NULL
                       CHECK (historical_average BETWEEN 1 AND 1000000000000),
    destination_new    INTEGER NOT NULL
                       CHECK (destination_new IN (0, 1)),
    transfers_10min    INTEGER NOT NULL
                       CHECK (transfers_10min BETWEEN 1 AND 1000000),
    score              INTEGER NOT NULL
                       CHECK (score BETWEEN 0 AND 100),
    level              TEXT NOT NULL
                       CHECK (level IN ('RENDAH', 'SEDANG', 'TINGGI')),
    reasons            TEXT NOT NULL
                       CHECK (json_valid(reasons) AND json_type(reasons) = 'array'),
    created_at         TEXT NOT NULL
) STRICT;