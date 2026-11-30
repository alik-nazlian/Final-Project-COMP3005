-- Sample data for the admin tables. Needs members with member_id 1, 2 and 3 to exist.
INSERT INTO admin (first_name, last_name, email) VALUES
('Priya', 'Nair', 'priya.nair@club.com'),
('Marcus', 'Chen', 'marcus.chen@club.com'),
('Sofia', 'Rossi', 'sofia.rossi@club.com');

-- Three bills, all created unpaid. Items go in first, because a paid bill is frozen by the trigger.
INSERT INTO checkout (member_id) VALUES (1), (2), (3);

INSERT INTO cart (bill_id, name, price) VALUES
(1, 'Monthly membership', 59.99),
(2, 'Monthly membership', 59.99),
(2, 'Personal training session', 75.00),
(3, 'Yoga class', 20.00);

-- Bill 1 is then paid by admin 1. Bills 2 and 3 stay open.
UPDATE checkout SET paid = TRUE, method = 'CARD', payment_date = '2026-11-02 10:15', admin_id = 1
WHERE bill_id = 1;

-- Equipment. Needs rooms 1 and 2 to exist.
INSERT INTO equipment (room_id, name, status, last_maintained) VALUES
(1, 'Yoga mats (set of 15)', 'Working', '2026-10-15'),
(2, 'Squat rack', 'Working', '2026-10-20'),
(2, 'Treadmill', 'Needs Repair', '2026-09-01');
