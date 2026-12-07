-- member sample data
-- part B needs the trainer's classes in first

-- PART A

INSERT INTO Members (first_name, last_name, email, phone, gender, date_of_birth) VALUES
('John',   'Smith',    'john.smith@email.com',    '613-555-0101', 'Male',   '1998-04-12'),
('Emily',  'Tremblay', 'emily.tremblay@email.com','613-555-0102', 'Female', '2001-09-30'),
('Omar',   'Farah',    'omar.farah@email.com',    '613-555-0103', 'Male',   '1995-01-22'),
('Priya',  'Patel',    'priya.patel@email.com',   '613-555-0104', 'Female', '1990-06-15'),
('Alex',   'Nguyen',   'alex.nguyen@email.com',   '613-555-0105', 'Other',  '2003-11-03');

INSERT INTO Room (capacity, purpose) VALUES
(20, 'Yoga'),
(30, 'Class'),
(2,  'Personal'),
(25, 'Class'),
(2,  'Personal');

INSERT INTO Goals (member_id, target_weight, target_body_fat, goal_set_at, status) VALUES
(1, 80.00, 15.00, '2026-09-01', 'Achieved'),
(1, 75.00, 12.00, '2026-11-01', 'Active'),
(2, 60.00, 22.00, '2026-10-15', 'Active'),
(3, 85.00, NULL,  '2026-10-20', 'Active'),
(4, NULL,  25.00, '2026-11-05', 'Active'),
(5, 70.00, 18.00, '2026-08-10', 'Abandoned');

-- a few entries per member so there's history
INSERT INTO Health (member_id, weight, height, heart_rate, body_fat, recorded_at) VALUES
(1, 88.50, 180.00, 72, 21.50, '2026-10-01 09:00'),
(1, 85.20, 180.00, 68, 19.80, '2026-11-01 09:00'),
(1, 83.00, 180.00, 65, 18.40, '2026-11-20 09:00'),
(2, 64.00, 165.00, 75, 25.00, '2026-10-20 18:00'),
(2, 62.50, 165.00, 72, 24.10, '2026-11-18 18:00'),
(3, 92.00, 185.00, 80, 24.00, '2026-11-10 07:30'),
(4, 70.00, 160.00, 70, 29.00, '2026-11-12 12:00'),
(5, 74.00, 175.00, 66, 20.00, '2026-11-15 16:00');


-- PART B
-- past classes, class ids might need changing depending on the trainer's data

INSERT INTO Register (member_id, class_id, status) VALUES
(1, 6, 'Attended'),
(2, 6, 'Attended'),
(3, 6, 'No Show'),
(1, 2, 'Attended'),
(4, 2, 'Attended'),
(1, 1, 'Registered'),
(5, 5, 'Registered'),
(2, 7, 'Registered');