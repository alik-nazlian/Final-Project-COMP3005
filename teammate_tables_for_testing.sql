-- The teammates' tables, copied from their ER doc and put in dependency order. For testing only.

CREATE TABLE IF NOT EXISTS Members (
	member_id INT GENERATED ALWAYS AS IDENTITY,
	first_name VARCHAR(50) NOT NULL,
	last_name VARCHAR(50) NOT NULL,
	email VARCHAR(255) UNIQUE NOT NULL,
	phone VARCHAR(20),
	gender VARCHAR(10),
	date_of_birth DATE NOT NULL,
	PRIMARY KEY (member_id),
	CHECK (gender IN ('Male', 'Female', 'Other')),
	CHECK (email LIKE '%_@_%._%') -- basic email format
);

CREATE TABLE IF NOT EXISTS Room (
	room_id INT GENERATED ALWAYS AS IDENTITY,
	capacity INT NOT NULL,
	purpose VARCHAR(255) NOT NULL,
	PRIMARY KEY (room_id),
	CHECK (capacity > 0),
	CHECK (purpose IN ('Yoga', 'Class', 'Personal'))
);

CREATE TABLE IF NOT EXISTS Goals (
	goal_id INT GENERATED ALWAYS AS IDENTITY,
	member_id INT NOT NULL,
	target_weight NUMERIC (5, 2),
	target_body_fat NUMERIC (4, 2),
	goal_set_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
	status VARCHAR(255) NOT NULL DEFAULT 'Active',
	PRIMARY KEY (goal_id),
	FOREIGN KEY (member_id)
		REFERENCES Members (member_id),
	CHECK (status IN ('Active', 'Achieved', 'Abandoned')),
	CHECK (target_weight > 0),
	CHECK (target_body_fat BETWEEN 1 AND 70),
	CHECK (target_weight IS NOT NULL OR target_body_fat IS NOT NULL) -- goal needs at least one target
);

CREATE TABLE IF NOT EXISTS Health (
	metric_id INT GENERATED ALWAYS AS IDENTITY,
	member_id INT NOT NULL,
	weight NUMERIC (5, 2),
	height NUMERIC (5, 2),
	heart_rate INT,
	body_fat NUMERIC (4, 2),
	recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, -- new row each time, no overwriting
	PRIMARY KEY (metric_id),
	FOREIGN KEY (member_id)
		REFERENCES Members (member_id),
	CHECK (weight > 0),
	CHECK (height > 0),
	CHECK (heart_rate BETWEEN 30 AND 250),
	CHECK (body_fat BETWEEN 1 AND 70)
);

CREATE TABLE IF NOT EXISTS Trainer (
	trainer_id INT GENERATED ALWAYS AS IDENTITY,
	first_name VARCHAR(50) NOT NULL,
	last_name VARCHAR(50) NOT NULL,
	email VARCHAR(255) UNIQUE NOT NULL,

	PRIMARY KEY(trainer_id)
);

CREATE TABLE IF NOT EXISTS Availability (
	trainer_id INT,
	weekday VARCHAR(9),
	start_time TIME,
	end_time TIME NOT NULL,

	PRIMARY KEY (trainer_id, weekday, start_time),
	
	FOREIGN KEY (trainer_id)
		REFERENCES Trainer(trainer_id),

	CHECK (start_time < end_time),
	CHECK (weekday IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'))
);

CREATE TABLE IF NOT EXISTS Classes (
	class_id INT GENERATED ALWAYS AS IDENTITY,
	trainer_id INT NOT NULL,
	room_id INT NOT NULL,
	class_name VARCHAR(255) NOT NULL,
	start_time TIME NOT NULL,
	end_time TIME NOT NULL,
	class_date DATE NOT NULL,
	capacity INT NOT NULL,
	price NUMERIC (5, 2) NOT NULL,
	status VARCHAR(255) NOT NULL DEFAULT 'Scheduled',

	PRIMARY KEY (class_id),

	FOREIGN KEY (trainer_id)
		REFERENCES Trainer(trainer_id),
	FOREIGN KEY (room_id)
		REFERENCES Room (room_id),

	CHECK (status IN ('Scheduled', 'Rescheduled', 'Cancelled', 'Completed')),
	CHECK (start_time < end_time),
	CHECK (capacity > 1), -- more than 1 so it's not considered personal
	CHECK (price >= 0) -- '=' if we want free class
);

CREATE TABLE IF NOT EXISTS Personal (
	session_id INT GENERATED ALWAYS AS IDENTITY,
	member_id INT NOT NULL,
	trainer_id INT NOT NULL,
	room_id INT NOT NULL,
	session_name VARCHAR(255) NOT NULL,
	start_time TIME NOT NULL,
	end_time TIME NOT NULL,
	session_date DATE NOT NULL,
	price NUMERIC (5, 2) NOT NULL,
	status VARCHAR(255) NOT NULL DEFAULT 'Scheduled',

	PRIMARY KEY (session_id),

	FOREIGN KEY (member_id)
		REFERENCES Members (member_id), 
	FOREIGN KEY (trainer_id)
		REFERENCES Trainer(trainer_id),
	FOREIGN KEY (room_id)
		REFERENCES Room (room_id),

	CHECK (status IN ('Scheduled', 'Rescheduled', 'Cancelled', 'Completed', 'No Show')),
	CHECK (start_time < end_time),
	CHECK (price >= 0)
);

CREATE TABLE IF NOT EXISTS Register (
	member_id INT,
	class_id INT,
	status VARCHAR(255) NOT NULL DEFAULT 'Registered',
	registered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY (member_id, class_id),
	FOREIGN KEY (member_id)
		REFERENCES Members (member_id),
	FOREIGN KEY (class_id)
		REFERENCES Classes (class_id),
	CHECK (status IN ('Registered', 'Attended', 'No Show', 'Cancelled'))
);
