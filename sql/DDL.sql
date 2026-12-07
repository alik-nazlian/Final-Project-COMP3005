-- member tables
-- part A goes first since Classes and Personal need Members and Room
-- part B goes after the trainer tables

-- PART A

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

CREATE TABLE IF NOT EXISTS Room (
    room_id INT GENERATED ALWAYS AS IDENTITY,
    capacity INT NOT NULL,
    purpose VARCHAR(255) NOT NULL,

    PRIMARY KEY (room_id),

    CHECK (capacity > 0),
    CHECK (purpose IN ('Yoga', 'Class', 'Personal'))
);


-- only one active goal per member
CREATE UNIQUE INDEX IF NOT EXISTS idx_one_active_goal
ON Goals (member_id) WHERE status = 'Active';

-- for grabbing the latest health entry on the dashboard
CREATE INDEX IF NOT EXISTS idx_health_member_time
ON Health (member_id, recorded_at DESC);

-- health history can't be edited, you have to log a new one
CREATE OR REPLACE FUNCTION block_health_update()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Health metrics cannot be edited. Log a new entry instead.';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_block_health_update ON Health;
CREATE TRIGGER trg_block_health_update
BEFORE UPDATE ON Health
FOR EACH ROW EXECUTE FUNCTION block_health_update();

-- Trainer DDL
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

-- PART B (needs the trainer tables first)

-- members register for classes (many to many)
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

-- class registration rules
CREATE OR REPLACE FUNCTION check_class_registration()
RETURNS TRIGGER AS $$
DECLARE
    c        Classes%ROWTYPE;
    room_cap INT;
    taken    INT;
BEGIN
    -- only care when someone is signing up
    IF NEW.status <> 'Registered'
       OR (TG_OP = 'UPDATE' AND OLD.status = 'Registered') THEN
        RETURN NEW;
    END IF;

    IF TG_OP = 'INSERT' AND EXISTS (
        SELECT 1 FROM Register
        WHERE member_id = NEW.member_id AND class_id = NEW.class_id
    ) THEN
        RAISE EXCEPTION 'Member % is already registered for this class', NEW.member_id;
    END IF;

    SELECT * INTO c FROM Classes WHERE class_id = NEW.class_id;
    SELECT capacity INTO room_cap FROM Room WHERE room_id = c.room_id;

    IF c.status NOT IN ('Scheduled', 'Rescheduled') THEN
        RAISE EXCEPTION 'Class % is %', c.class_name, c.status;
    END IF;

    IF c.class_date < CURRENT_DATE THEN
        RAISE EXCEPTION 'Class % has already happened', c.class_name;
    END IF;

    SELECT COUNT(*) INTO taken FROM Register
    WHERE class_id = NEW.class_id AND status <> 'Cancelled';

    IF taken >= LEAST(c.capacity, room_cap) THEN
        RAISE EXCEPTION 'Class % is full (% spots)', c.class_name, LEAST(c.capacity, room_cap);
    END IF;

    -- can't be in two places at once
    IF EXISTS (
        SELECT 1 FROM Register r JOIN Classes x ON x.class_id = r.class_id
        WHERE r.member_id = NEW.member_id AND r.class_id <> NEW.class_id
          AND r.status = 'Registered' AND x.class_date = c.class_date
          AND x.start_time < c.end_time AND x.end_time > c.start_time
    ) OR EXISTS (
        SELECT 1 FROM Personal p
        WHERE p.member_id = NEW.member_id AND p.status IN ('Scheduled', 'Rescheduled')
          AND p.session_date = c.class_date
          AND p.start_time < c.end_time AND p.end_time > c.start_time
    ) THEN
        RAISE EXCEPTION 'Member % already has something booked at that time', NEW.member_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_class_registration ON Register;
CREATE TRIGGER trg_class_registration
BEFORE INSERT OR UPDATE ON Register
FOR EACH ROW EXECUTE FUNCTION check_class_registration();

-- PT booking rules
CREATE OR REPLACE FUNCTION check_pt_booking()
RETURNS TRIGGER AS $$
BEGIN
    -- cancelling doesn't need any checks
    IF NEW.status NOT IN ('Scheduled', 'Rescheduled') THEN
        RETURN NEW;
    END IF;

    -- trainer has to be available that day for the whole session
    IF NOT EXISTS (
        SELECT 1 FROM Availability a
        WHERE a.trainer_id = NEW.trainer_id
          AND a.weekday = TO_CHAR(NEW.session_date, 'FMDay')
          AND a.start_time <= NEW.start_time
          AND a.end_time   >= NEW.end_time
    ) THEN
        RAISE EXCEPTION 'Trainer % is not available on % from % to %',
            NEW.trainer_id, TO_CHAR(NEW.session_date, 'FMDay'), NEW.start_time, NEW.end_time;
    END IF;

    -- trainer can't already be busy
    IF EXISTS (
        SELECT 1 FROM Personal p
        WHERE p.trainer_id = NEW.trainer_id AND p.session_id <> NEW.session_id
          AND p.status IN ('Scheduled', 'Rescheduled') AND p.session_date = NEW.session_date
          AND p.start_time < NEW.end_time AND p.end_time > NEW.start_time
    ) OR EXISTS (
        SELECT 1 FROM Classes c
        WHERE c.trainer_id = NEW.trainer_id
          AND c.status IN ('Scheduled', 'Rescheduled') AND c.class_date = NEW.session_date
          AND c.start_time < NEW.end_time AND c.end_time > NEW.start_time
    ) THEN
        RAISE EXCEPTION 'Trainer % is already booked at that time', NEW.trainer_id;
    END IF;

    -- room can't be double booked
    IF EXISTS (
        SELECT 1 FROM Personal p
        WHERE p.room_id = NEW.room_id AND p.session_id <> NEW.session_id
          AND p.status IN ('Scheduled', 'Rescheduled') AND p.session_date = NEW.session_date
          AND p.start_time < NEW.end_time AND p.end_time > NEW.start_time
    ) OR EXISTS (
        SELECT 1 FROM Classes c
        WHERE c.room_id = NEW.room_id
          AND c.status IN ('Scheduled', 'Rescheduled') AND c.class_date = NEW.session_date
          AND c.start_time < NEW.end_time AND c.end_time > NEW.start_time
    ) THEN
        RAISE EXCEPTION 'Room % is already booked at that time', NEW.room_id;
    END IF;

    -- member can't be double booked either
    IF EXISTS (
        SELECT 1 FROM Personal p
        WHERE p.member_id = NEW.member_id AND p.session_id <> NEW.session_id
          AND p.status IN ('Scheduled', 'Rescheduled') AND p.session_date = NEW.session_date
          AND p.start_time < NEW.end_time AND p.end_time > NEW.start_time
    ) OR EXISTS (
        SELECT 1 FROM Register r JOIN Classes c ON c.class_id = r.class_id
        WHERE r.member_id = NEW.member_id AND r.status = 'Registered'
          AND c.class_date = NEW.session_date
          AND c.start_time < NEW.end_time AND c.end_time > NEW.start_time
    ) THEN
        RAISE EXCEPTION 'Member % already has something booked at that time', NEW.member_id;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_pt_booking ON Personal;
CREATE TRIGGER trg_pt_booking
BEFORE INSERT OR UPDATE ON Personal
FOR EACH ROW EXECUTE FUNCTION check_pt_booking();

-- dashboard view
CREATE OR REPLACE VIEW Member_Dashboard AS
SELECT m.member_id,
       m.first_name,
       m.last_name,
       h.weight, h.height, h.heart_rate, h.body_fat,
       h.recorded_at AS last_recorded,
       g.target_weight, g.target_body_fat,
       (SELECT COUNT(*) FROM Register r
        WHERE r.member_id = m.member_id AND r.status = 'Attended') AS past_classes,
       (SELECT COUNT(*) FROM Personal p
        WHERE p.member_id = m.member_id AND p.session_date >= CURRENT_DATE
          AND p.status IN ('Scheduled', 'Rescheduled'))
     + (SELECT COUNT(*) FROM Register r JOIN Classes c ON c.class_id = r.class_id
        WHERE r.member_id = m.member_id AND r.status = 'Registered'
          AND c.class_date >= CURRENT_DATE
          AND c.status IN ('Scheduled', 'Rescheduled')) AS upcoming_sessions
FROM Members m
LEFT JOIN LATERAL (
    SELECT * FROM Health
    WHERE member_id = m.member_id
    ORDER BY recorded_at DESC LIMIT 1
) h ON TRUE
LEFT JOIN Goals g ON g.member_id = m.member_id AND g.status = 'Active';

-- admin tables: Admin, Checkout (the bill), Cart (items on the bill)
-- needs Members to exist first since Checkout points to it

CREATE TABLE admin (
    admin_id   SERIAL PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE
);

-- one row per bill, method and payment_date stay NULL until it's paid
CREATE TABLE checkout (
    bill_id      SERIAL PRIMARY KEY,
    member_id    INT NOT NULL REFERENCES members(member_id),
    admin_id     INT REFERENCES admin(admin_id),      -- admin who approved it
    paid         BOOLEAN NOT NULL DEFAULT FALSE,
    method       TEXT CHECK (method IN ('CARD', 'DEBIT', 'CASH')),
    payment_date TIMESTAMP,
    -- paid needs a method and date, unpaid can't have either
    CHECK ((paid AND method IS NOT NULL AND payment_date IS NOT NULL)
        OR (NOT paid AND method IS NULL AND payment_date IS NULL))
);

-- one row per charge on a bill
CREATE TABLE cart (
    item_id SERIAL PRIMARY KEY,
    bill_id INT NOT NULL REFERENCES checkout(bill_id) ON DELETE CASCADE,
    name    TEXT NOT NULL,
    price   NUMERIC(10,2) NOT NULL CHECK (price >= 0)
);

-- INDEX: for finding all the items on a bill, used by every lookup and total
CREATE INDEX idx_cart_bill_id ON cart (bill_id);

-- VIEW: total and item count get calculated here instead of stored
CREATE VIEW bill_summary AS
SELECT c.bill_id, c.member_id, c.paid, c.method, c.payment_date,
       COUNT(ct.item_id)           AS item_count,
       COALESCE(SUM(ct.price), 0)  AS total
FROM checkout c
LEFT JOIN cart ct ON ct.bill_id = c.bill_id
GROUP BY c.bill_id, c.member_id, c.paid, c.method, c.payment_date;

-- TRIGGER: once a bill is paid its items can't change, so no double charging
CREATE FUNCTION block_paid_bill_changes() RETURNS trigger AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM checkout
               WHERE bill_id = COALESCE(NEW.bill_id, OLD.bill_id) AND paid) THEN
        RAISE EXCEPTION 'Bill % is already paid, its items cannot be changed.',
                        COALESCE(NEW.bill_id, OLD.bill_id);
    END IF;
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER cart_frozen_when_paid
BEFORE INSERT OR UPDATE OR DELETE ON cart
FOR EACH ROW EXECUTE FUNCTION block_paid_bill_changes();

-- equipment, each one belongs to a room (needs Room first)
CREATE TABLE equipment (
    equipment_id    SERIAL PRIMARY KEY,
    room_id         INT NOT NULL REFERENCES room(room_id),
    name            TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'Working'
                    CHECK (status IN ('Working', 'Needs Repair', 'Out of Service')),
    last_maintained DATE
);
