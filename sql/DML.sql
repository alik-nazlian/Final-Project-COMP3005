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
-- class 4 (Nov 26) already happened, the rest are upcoming

INSERT INTO Register (member_id, class_id, status) VALUES
(1, 4, 'Attended'),
(2, 4, 'Attended'),
(3, 4, 'No Show'),
(4, 4, 'Attended'),
(1, 1, 'Registered'),
(5, 3, 'Registered'),
(2, 5, 'Registered');

-- Trainer sample data 
INSERT INTO Trainer (first_name, last_name, email) VALUES
('Lena', 'Hija', 'lena.hija@trainer.com'),
('Marcus', 'Dool', 'marcus.dool@trainer.com'),
('Mack', 'Zeya', 'mack.zeya@trainer.com'),
('Mia', 'Smoot', 'mia.smoot@trainer.com'),
('Chris', 'Haile', 'chris.haile@trainer.com');

INSERT INTO Availability (trainer_id, weekday, start_time, end_time) VALUES
(1, 'Tuesday', '08:00', '16:00'),
(1, 'Sunday', '10:00', '17:00'),
(2, 'Monday', '10:00', '18:00'),
(2, 'Tuesday', '08:00', '14:00'),
(3, 'Saturday', '08:00', '20:00'),
(4, 'Wednesday', '08:00', '16:00'),
(4, 'Thursday', '08:00', '20:00'),
(5, 'Friday', '09:00', '17:00');

INSERT INTO Classes (trainer_id, room_id, class_name, start_time, end_time, class_date, capacity, price, status) VALUES
(1, 1, 'Morning Yoga', '08:00', '09:00', '2026-12-15', 15, 20.00, 'Scheduled'),
(1, 2, 'Cardio', '13:00', '14:00', '2026-12-06', 18, 35.00, 'Scheduled'),
(2, 1, 'Lunch Pilates', '11:00', '12:00', '2026-12-14', 15, 40.00, 'Scheduled'),
(4, 2, 'Lifting and Form', '12:00', '14:00', '2026-12-22', 10, 35.00, 'Cancelled'),
(3, 1, 'Full Body Workout', '10:00', '11:00', '2026-12-12', 15, 20.00, 'Scheduled'),
(2, 2, 'Strengthen Your Strength', '18:00', '20:00', '2026-11-26', 10, 35.00, 'Completed'),
(5, 1, 'Senior Focused', '09:00', '10:00', '2026-12-18', 15, 15.00, 'Scheduled'),
(5, 1, 'Senior Focused', '13:00', '14:00', '2026-12-18', 15, 15.00, 'Scheduled');

INSERT INTO Personal (member_id, trainer_id, room_id, session_name, start_time, end_time, session_date, price, status) VALUES
(2, 2, 3, 'Form Focused', '14:00', '16:00', '2026-12-14', 60.00, 'Scheduled'),
(3, 1, 3, 'Slow Paced Workout', '10:00', '12:00', '2026-12-20', 55.00, 'Scheduled'),
(3, 1, 5, 'One-On-One Pilates', '15:00', '16:00', '2026-12-13', 75.00, 'Cancelled'),
(4, 3, 5, 'Marathon Run', '09:00', '12:00', '2026-12-26', 110.00, 'Scheduled'),
(5, 2, 3, 'Glute Workout', '16:00', '17:00', '2026-11-30', 50.00, 'Completed');

-- admin sample data, needs members 1, 2 and 3 to exist
INSERT INTO admin (first_name, last_name, email) VALUES
('Priya', 'Nair', 'priya.nair@club.com'),
('Marcus', 'Chen', 'marcus.chen@club.com'),
('Sofia', 'Rossi', 'sofia.rossi@club.com');

-- 3 bills, all unpaid at first. items go in before paying because the trigger locks paid bills
INSERT INTO checkout (member_id) VALUES (1), (2), (3);

INSERT INTO cart (bill_id, name, price) VALUES
(1, 'Monthly membership', 59.99),
(2, 'Monthly membership', 59.99),
(2, 'Personal training session', 75.00),
(3, 'Yoga class', 20.00);

-- bill 1 gets paid by admin 1, 2 and 3 stay open
UPDATE checkout SET paid = TRUE, method = 'CARD', payment_date = '2026-11-02 10:15', admin_id = 1
WHERE bill_id = 1;

-- equipment, needs rooms 1 and 2
INSERT INTO equipment (room_id, name, status, last_maintained) VALUES
(1, 'Yoga mats (set of 15)', 'Working', '2026-10-15'),
(2, 'Squat rack', 'Working', '2026-10-20'),
(2, 'Treadmill', 'Needs Repair', '2026-09-01');
