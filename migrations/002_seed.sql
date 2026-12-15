-- 002: demo data. Every demo account has the password "splitmate-demo" (only its bcrypt hash is stored).
INSERT INTO users (email, password_hash) VALUES
  ('lucia@splitmate.test', '$2b$12$Quaxwa0SLQjwFEssZU4AceG9SxF5VGAGb0uBcAvukhLUMWXCf/4ou'),
  ('marco@splitmate.test', '$2b$12$Quaxwa0SLQjwFEssZU4AceG9SxF5VGAGb0uBcAvukhLUMWXCf/4ou'),
  ('ana@splitmate.test',   '$2b$12$Quaxwa0SLQjwFEssZU4AceG9SxF5VGAGb0uBcAvukhLUMWXCf/4ou');

INSERT INTO groups (name, currency) VALUES
  ('Piso Ruzafa', 'EUR'),
  ('Trip to Lisbon', 'EUR'),
  ('Erasmus dinner club', 'EUR');

-- Lucía is in the first two groups but not in the third.
INSERT INTO memberships (user_id, group_id, role) VALUES
  (1, 1, 'owner'), (2, 1, 'member'), (3, 1, 'member'),
  (1, 2, 'member'), (2, 2, 'owner'),
  (2, 3, 'owner'), (3, 3, 'member');
