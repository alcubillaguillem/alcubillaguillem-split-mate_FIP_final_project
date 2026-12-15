-- 006: example expenses for the demo groups, so a new reader sees balances and a dashboard at once.
-- Amounts are integer cents; each expense is split equally and the leftover cent goes to the payer.
-- Tests do not load this file: they start from the seed (002 and 005) with no expenses.
CREATE TEMP TABLE demo (description TEXT, payer TEXT, cents INTEGER, days_ago INTEGER, category TEXT, grp TEXT) ON COMMIT DROP;
INSERT INTO demo VALUES
  ('Rent December',        'lucia@splitmate.test', 120000, 14, 'rent',      'Piso Ruzafa'),
  ('Mercadona',            'marco@splitmate.test',   4235,  9, 'food',      'Piso Ruzafa'),
  ('Electricity',          'ana@splitmate.test',     6390,  6, 'utilities', 'Piso Ruzafa'),
  ('Internet',             'lucia@splitmate.test',   3000,  3, 'utilities', 'Piso Ruzafa'),
  ('Lidl',                 'ana@splitmate.test',     2817,  1, 'food',      'Piso Ruzafa'),
  ('Flights VLC-LIS',      'marco@splitmate.test',  18640, 20, 'transport', 'Trip to Lisbon'),
  ('Hostel two nights',    'lucia@splitmate.test',   9600, 18, 'rent',      'Trip to Lisbon'),
  ('Pastéis de Belém',     'lucia@splitmate.test',    840, 17, 'food',      'Trip to Lisbon');

INSERT INTO expenses (group_id, payer_id, description, amount_cents, spent_on, category)
SELECT g.id, u.id, d.description, d.cents, CURRENT_DATE - d.days_ago, d.category
FROM demo d JOIN groups g ON g.name = d.grp JOIN users u ON u.email = d.payer;

-- Equal shares between every member of the group; the payer also takes the leftover cents.
INSERT INTO expense_shares (expense_id, user_id, amount_cents)
SELECT e.id, m.user_id,
       e.amount_cents / n.members + CASE WHEN m.user_id = e.payer_id THEN mod(e.amount_cents, n.members) ELSE 0 END
FROM expenses e
JOIN memberships m ON m.group_id = e.group_id
JOIN (SELECT group_id, count(*) AS members FROM memberships GROUP BY group_id) n ON n.group_id = e.group_id
WHERE NOT EXISTS (SELECT 1 FROM expense_shares s WHERE s.expense_id = e.id);
