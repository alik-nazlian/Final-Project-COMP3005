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