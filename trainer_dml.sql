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
(1, 3, 'Cardio', '13:00', '14:00', '2026-12-06', 18, 35.00, 'Scheduled'),
(2, 1, 'Lunch Pilates', '11:00', '12:00', '2026-12-14', 15, 40.00, 'Scheduled'),
(2, 2, 'Lifting and Form', '12:00', '14:00', '2026-12-22', 10, 35.00, 'Cancelled'),
(3, 1, 'Full Body Workout', '10:00', '11:00', '2026-12-12', 15, 20.00, 'Scheduled'),
(4, 2, 'Strengthen Your Strength', '18:00', '20:00', '2026-11-26', 10, 35.00, 'Completed'),
(5, 1, 'Senior Focused', '09:00', '10:00', '2026-12-18', 15, 15.00, 'Scheduled'),
(5, 1, 'Senior Focused', '13:00', '14:00', '2026-12-18', 15, 15.00, 'Scheduled');

INSERT INTO Personal (member_id, trainer_id, room_id, session_name, start_time, end_time, session_date, price, status) VALUES
(2, 2, 4, 'Form Focused', '14:00', '16:00', '2026-12-14', 60.00, 'Scheduled'),
(3, 1, 4, 'Slow Paced Workout', '10:00', '12:00', '2026-12-20', 55.00, 'Scheduled'),
(3, 1, 4, 'One-On-One Pilates', '15:00', '16:00', '2026-12-13', 75.00, 'Cancelled'),
(4, 3, 4, 'Marathon Run', '09:00', '12:00', '2026-12-26', 110.00, 'Scheduled'),
(5, 2, 4, 'Glute Workout', '16:00', '17:00', '2026-11-30', 50.00, 'Completed');
