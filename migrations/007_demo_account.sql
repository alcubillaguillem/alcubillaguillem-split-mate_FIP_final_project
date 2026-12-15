-- 007: one demo account with three months of data, to show Home, the tabs and the group pages.
-- Sign in as demo@splitmate.test with the password "splitmate-demo" (the same bcrypt hash as the other demo accounts).
-- Tests do not load this file. Amounts are integer cents; shares are equal and the leftover cent goes to the payer.
INSERT INTO users (email, password_hash) VALUES
  ('demo@splitmate.test', '$2b$12$Quaxwa0SLQjwFEssZU4AceG9SxF5VGAGb0uBcAvukhLUMWXCf/4ou');

INSERT INTO groups (name, currency, kind) VALUES
  ('Piso Benimaclet', 'EUR', 'flat'),
  ('Piso Studentski grad', 'EUR', 'flat'),
  ('Interrail Italia', 'EUR', 'trip'),
  ('Weekend en Oporto', 'EUR', 'trip');

CREATE TEMP TABLE demo_members (grp TEXT, email TEXT, role TEXT) ON COMMIT DROP;
INSERT INTO demo_members VALUES
  ('Piso Benimaclet',      'demo@splitmate.test',  'owner'),
  ('Piso Benimaclet',      'lucia@splitmate.test', 'member'),
  ('Piso Benimaclet',      'marco@splitmate.test', 'member'),
  ('Piso Studentski grad', 'demo@splitmate.test',  'owner'),
  ('Piso Studentski grad', 'ana@splitmate.test',   'member'),
  ('Interrail Italia',     'lucia@splitmate.test', 'owner'),
  ('Interrail Italia',     'demo@splitmate.test',  'member'),
  ('Interrail Italia',     'ana@splitmate.test',   'member'),
  ('Weekend en Oporto',    'demo@splitmate.test',  'owner'),
  ('Weekend en Oporto',    'marco@splitmate.test', 'member');

INSERT INTO memberships (user_id, group_id, role)
SELECT u.id, g.id, d.role FROM demo_members d JOIN users u ON u.email = d.email JOIN groups g ON g.name = d.grp;

CREATE TEMP TABLE demo_expenses (description TEXT, payer TEXT, cents INTEGER, days_ago INTEGER, category TEXT, grp TEXT) ON COMMIT DROP;
INSERT INTO demo_expenses VALUES
  -- Piso Benimaclet: demo, lucia, marco
  ('Rent October',            'demo',  135000, 75, 'rent',      'Piso Benimaclet'),
  ('Rent November',           'lucia', 135000, 45, 'rent',      'Piso Benimaclet'),
  ('Rent December',           'marco', 135000, 14, 'rent',      'Piso Benimaclet'),
  ('Electricity Oct-Nov',     'marco',   8734, 40, 'utilities', 'Piso Benimaclet'),
  ('Internet October',        'demo',    3500, 70, 'utilities', 'Piso Benimaclet'),
  ('Internet November',       'demo',    3500, 40, 'utilities', 'Piso Benimaclet'),
  ('Internet December',       'demo',    3500, 10, 'utilities', 'Piso Benimaclet'),
  ('Water',                   'lucia',   4120,  8, 'utilities', 'Piso Benimaclet'),
  ('Mercadona',               'marco',   5267, 60, 'food',      'Piso Benimaclet'),
  ('Consum',                  'lucia',   3845, 33, 'food',      'Piso Benimaclet'),
  ('Mercadona',               'demo',    6112, 12, 'food',      'Piso Benimaclet'),
  ('Lidl',                    'marco',   2987,  4, 'food',      'Piso Benimaclet'),
  ('Paella night',            'demo',    4590,  2, 'food',      'Piso Benimaclet'),
  ('Cleaning products',       'lucia',   1875, 20, 'other',     'Piso Benimaclet'),
  ('Toilet paper and soap',   'marco',    960,  6, 'other',     'Piso Benimaclet'),
  ('Cinema Kinépolis',        'demo',    2700,  5, 'leisure',   'Piso Benimaclet'),
  -- Piso Studentski grad: demo, ana
  ('Rent Sofia October',      'ana',    50000, 72, 'rent',      'Piso Studentski grad'),
  ('Rent Sofia November',     'demo',   50000, 42, 'rent',      'Piso Studentski grad'),
  ('Rent Sofia December',     'ana',    50000, 13, 'rent',      'Piso Studentski grad'),
  ('Heating',                 'ana',     6480, 25, 'utilities', 'Piso Studentski grad'),
  ('Billa',                   'demo',    3420, 18, 'food',      'Piso Studentski grad'),
  ('Kaufland',                'ana',     4755,  3, 'food',      'Piso Studentski grad'),
  ('Shopska salad dinner',    'demo',    2240,  1, 'food',      'Piso Studentski grad'),
  -- Interrail Italia: lucia, demo, ana
  ('Interrail passes',        'lucia',  58500, 55, 'transport', 'Interrail Italia'),
  ('Hostel Rome',             'demo',   16800, 50, 'rent',      'Interrail Italia'),
  ('Colosseum tickets',       'ana',     5400, 49, 'leisure',   'Interrail Italia'),
  ('Pizza in Trastevere',     'demo',    4650, 49, 'food',      'Interrail Italia'),
  ('Train Rome-Florence',     'ana',     6900, 47, 'transport', 'Interrail Italia'),
  ('Hostel Florence',         'lucia',  13500, 46, 'rent',      'Interrail Italia'),
  ('Uffizi',                  'demo',    7500, 45, 'leisure',   'Interrail Italia'),
  ('Gelato',                  'ana',     1350, 45, 'food',      'Interrail Italia'),
  -- Weekend en Oporto: demo, marco
  ('Flights VLC-OPO',         'marco',  14260,  9, 'transport', 'Weekend en Oporto'),
  ('Airbnb Ribeira',          'demo',   18400,  8, 'rent',      'Weekend en Oporto'),
  ('Francesinhas',            'marco',   3280,  8, 'food',      'Weekend en Oporto'),
  ('Port wine cellar tour',   'demo',    3000,  7, 'leisure',   'Weekend en Oporto'),
  ('Metro and tram',          'marco',   1240,  7, 'transport', 'Weekend en Oporto'),
  ('Livraria Lello',          'demo',    1000,  7, 'leisure',   'Weekend en Oporto');

INSERT INTO expenses (group_id, payer_id, description, amount_cents, spent_on, category)
SELECT g.id, u.id, d.description, d.cents, CURRENT_DATE - d.days_ago, d.category
FROM demo_expenses d JOIN groups g ON g.name = d.grp JOIN users u ON u.email = d.payer || '@splitmate.test';

INSERT INTO expense_shares (expense_id, user_id, amount_cents)
SELECT e.id, m.user_id,
       e.amount_cents / n.members + CASE WHEN m.user_id = e.payer_id THEN mod(e.amount_cents, n.members) ELSE 0 END
FROM expenses e
JOIN memberships m ON m.group_id = e.group_id
JOIN (SELECT group_id, count(*) AS members FROM memberships GROUP BY group_id) n ON n.group_id = e.group_id
WHERE NOT EXISTS (SELECT 1 FROM expense_shares s WHERE s.expense_id = e.id);

-- Two repayments: ana gives demo money back in Sofia, demo pays lucia back for the Interrail passes.
INSERT INTO expenses (group_id, payer_id, description, amount_cents, spent_on, category, kind)
SELECT g.id, p.id, 'Repayment to ' || r.email, x.cents, CURRENT_DATE - x.days_ago, 'other', 'repayment'
FROM (VALUES ('Piso Studentski grad', 'ana@splitmate.test', 'demo@splitmate.test', 10000, 20),
             ('Interrail Italia', 'demo@splitmate.test', 'lucia@splitmate.test', 15000, 30)) AS x(grp, payer, receiver, cents, days_ago)
JOIN groups g ON g.name = x.grp JOIN users p ON p.email = x.payer JOIN users r ON r.email = x.receiver;

INSERT INTO expense_shares (expense_id, user_id, amount_cents)
SELECT e.id, u.id, e.amount_cents
FROM expenses e JOIN users u ON e.description = 'Repayment to ' || u.email
WHERE e.kind = 'repayment' AND NOT EXISTS (SELECT 1 FROM expense_shares s WHERE s.expense_id = e.id);
