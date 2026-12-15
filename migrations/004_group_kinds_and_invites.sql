-- 004: a group is a shared flat or a trip, and owners can share a join link.
ALTER TABLE groups ADD COLUMN kind TEXT NOT NULL DEFAULT 'flat' CHECK (kind IN ('flat', 'trip'));

CREATE TABLE invites (
    token      TEXT PRIMARY KEY,         -- random, the only secret in the link
    group_id   INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    created_by INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL
);
