-- 003: expenses and their shares (users <-> expenses). Money is integer cents.
CREATE TABLE expenses (
    id           SERIAL PRIMARY KEY,
    group_id     INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    payer_id     INTEGER NOT NULL REFERENCES users(id),
    description  TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    spent_on     DATE NOT NULL,
    category     TEXT NOT NULL,
    kind         TEXT NOT NULL DEFAULT 'expense' CHECK (kind IN ('expense', 'repayment')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE expense_shares (
    expense_id   INTEGER NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
    PRIMARY KEY (expense_id, user_id)
);

CREATE INDEX expenses_group_idx ON expenses (group_id, spent_on DESC, id DESC);
