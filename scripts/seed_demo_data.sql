INSERT INTO users (id, user_code, full_name, email, phone, address)
VALUES
  (1, 'U0001', 'Alex Chen', 'alex.chen@example.com', '3125551001', 'Chicago, IL'),
  (2, 'U0002', 'Maya Patel', 'maya.patel@example.com', '3125551002', 'Austin, TX'),
  (3, 'U0003', 'Jordan Lee', 'jordan.lee@example.com', '3125551003', 'Seattle, WA'),
  (4, 'U0004', 'Sofia Rivera', 'sofia.rivera@example.com', '3125551004', 'Boston, MA'),
  (5, 'U0005', 'Ethan Brooks', 'ethan.brooks@example.com', '3125551005', 'Denver, CO')
ON CONFLICT (user_code) DO NOTHING;

INSERT INTO financial_accounts (
  id, user_id, account_code, account_type, institution_name, account_last4, currency, status
)
VALUES
  (1, 1, 'A1001', 'checking', 'Chase', '1024', 'USD', 'active'),
  (2, 1, 'A1002', 'credit_card', 'Chase Sapphire', '4408', 'USD', 'active'),
  (3, 2, 'A2001', 'checking', 'Bank of America', '7731', 'USD', 'active'),
  (4, 2, 'A2002', 'credit_card', 'Amex Gold', '2874', 'USD', 'active'),
  (5, 3, 'A3001', 'checking', 'Capital One', '9912', 'USD', 'active'),
  (6, 3, 'A3002', 'savings', 'Capital One', '2210', 'USD', 'active'),
  (7, 4, 'A4001', 'checking', 'Wells Fargo', '1188', 'USD', 'active'),
  (8, 4, 'A4002', 'credit_card', 'Citi Double Cash', '6621', 'USD', 'active'),
  (9, 5, 'A5001', 'checking', 'Discover', '9081', 'USD', 'active'),
  (10, 5, 'A5002', 'credit_card', 'Discover It', '4457', 'USD', 'active')
ON CONFLICT (account_code) DO NOTHING;

INSERT INTO transactions (
  id, user_id, account_id, transaction_code, transaction_date, merchant_name, category, amount, direction, payment_method, description
)
VALUES
  (1, 1, 1, 'T1001', '2026-03-01T14:00:00+00:00', 'Acme Payroll', 'salary', 4200.00, 'income', 'ach', 'Biweekly payroll deposit'),
  (2, 1, 1, 'T1002', '2026-03-03T16:00:00+00:00', 'Lakeshore Apartments', 'rent', 1650.00, 'expense', 'ach', 'Monthly rent'),
  (3, 1, 2, 'T1003', '2026-03-05T19:40:00+00:00', 'Whole Foods', 'groceries', 96.42, 'expense', 'credit_card', 'Weekly grocery trip'),
  (4, 1, 2, 'T1004', '2026-03-06T20:10:00+00:00', 'Netflix', 'subscriptions', 15.49, 'expense', 'credit_card', 'Streaming subscription'),
  (5, 1, 2, 'T1005', '2026-03-08T18:25:00+00:00', 'Sushi K', 'dining', 86.40, 'expense', 'credit_card', 'Dinner with friends'),
  (6, 1, 2, 'T1006', '2026-03-10T13:12:00+00:00', 'Spotify', 'subscriptions', 10.99, 'expense', 'credit_card', 'Music subscription'),
  (7, 1, 2, 'T1007', '2026-03-12T12:05:00+00:00', 'Sweetgreen', 'dining', 18.75, 'expense', 'credit_card', 'Lunch'),
  (8, 1, 2, 'T1008', '2026-03-14T22:30:00+00:00', 'United Airlines', 'travel', 428.60, 'expense', 'credit_card', 'Weekend flight'),
  (9, 1, 2, 'T1009', '2026-03-18T18:10:00+00:00', 'Maple House', 'dining', 142.80, 'expense', 'credit_card', 'Team dinner'),
  (10, 1, 1, 'T1010', '2026-03-19T15:20:00+00:00', 'Acme Payroll', 'salary', 4200.00, 'income', 'ach', 'Biweekly payroll deposit'),
  (11, 1, 2, 'T1011', '2026-03-22T11:10:00+00:00', 'Target', 'shopping', 64.21, 'expense', 'credit_card', 'Household items'),
  (12, 1, 2, 'T1012', '2026-03-24T20:18:00+00:00', 'DoorDash', 'dining', 33.16, 'expense', 'credit_card', 'Late dinner delivery'),
  (13, 1, 2, 'T1013', '2026-03-28T17:30:00+00:00', 'ComEd', 'utilities', 112.37, 'expense', 'credit_card', 'Electric bill'),
  (14, 1, 2, 'T1014', '2026-03-30T16:15:00+00:00', 'Amazon', 'shopping', 74.99, 'expense', 'credit_card', 'Office accessories'),
  (15, 1, 2, 'T1015', '2026-04-01T13:55:00+00:00', 'Netflix', 'subscriptions', 15.49, 'expense', 'credit_card', 'Streaming subscription'),
  (16, 1, 2, 'T1016', '2026-04-03T18:05:00+00:00', 'CAVA', 'dining', 21.22, 'expense', 'credit_card', 'Dinner'),
  (17, 1, 2, 'T1017', '2026-04-04T09:40:00+00:00', 'Apple', 'refund', 24.99, 'income', 'card_refund', 'App Store refund'),
  (18, 2, 3, 'T2001', '2026-03-04T13:00:00+00:00', 'Blue Ocean Payroll', 'salary', 5100.00, 'income', 'ach', 'Salary deposit'),
  (19, 2, 4, 'T2002', '2026-03-11T18:00:00+00:00', 'Equinox', 'subscriptions', 189.00, 'expense', 'credit_card', 'Gym membership'),
  (20, 2, 4, 'T2003', '2026-03-18T18:00:00+00:00', 'Southwest', 'travel', 356.84, 'expense', 'credit_card', 'Conference flight'),
  (21, 3, 5, 'T3001', '2026-03-02T12:00:00+00:00', 'Northwind Payroll', 'salary', 6100.00, 'income', 'ach', 'Salary deposit'),
  (22, 3, 5, 'T3002', '2026-03-07T16:20:00+00:00', 'Landlord', 'rent', 2100.00, 'expense', 'ach', 'Monthly rent'),
  (23, 4, 8, 'T4001', '2026-03-06T21:10:00+00:00', 'Hulu', 'subscriptions', 19.99, 'expense', 'credit_card', 'Streaming bundle'),
  (24, 5, 10, 'T5001', '2026-03-20T17:20:00+00:00', 'REI', 'shopping', 245.00, 'expense', 'credit_card', 'Camping gear')
ON CONFLICT (transaction_code) DO NOTHING;

INSERT INTO subscriptions (
  id, user_id, merchant_name, amount, billing_cycle, next_due_date, status
)
VALUES
  (1, 1, 'Netflix', 15.49, 'monthly', '2026-04-15', 'active'),
  (2, 1, 'Spotify', 10.99, 'monthly', '2026-04-10', 'active'),
  (3, 1, 'ComEd', 112.37, 'monthly', '2026-04-28', 'active'),
  (4, 2, 'Equinox', 189.00, 'monthly', '2026-04-11', 'active'),
  (5, 4, 'Hulu', 19.99, 'monthly', '2026-04-06', 'active')
ON CONFLICT DO NOTHING;

INSERT INTO user_preferences (
  id, user_id, preferred_name, response_style, response_length, preferred_language, focus_topics, additional_preferences
)
VALUES
  (1, 1, 'Alex', 'plain_english', 'short', 'en', 'subscriptions, dining, monthly spending', 'Prefer concise summaries')
ON CONFLICT (user_id) DO NOTHING;
