-- Admin tables, matching the group ER: Admin, Checkout (the bill), Cart (the bill's items).
-- Run AFTER the Members table exists, because Checkout points to it.

CREATE TABLE admin (
    admin_id   SERIAL PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE
);

-- One row per bill. method and payment_date stay NULL until the bill is paid.
CREATE TABLE checkout (
    bill_id      SERIAL PRIMARY KEY,
    member_id    INT NOT NULL REFERENCES members(member_id),
    admin_id     INT REFERENCES admin(admin_id),      -- the admin who approved the payment
    paid         BOOLEAN NOT NULL DEFAULT FALSE,
    method       TEXT CHECK (method IN ('CARD', 'DEBIT', 'CASH')),
    payment_date TIMESTAMP,
    -- A paid bill must have a method and a date, and an unpaid bill must have neither.
    CHECK ((paid AND method IS NOT NULL AND payment_date IS NOT NULL)
        OR (NOT paid AND method IS NULL AND payment_date IS NULL))
);

-- One row per charge on a bill.
CREATE TABLE cart (
    item_id SERIAL PRIMARY KEY,
    bill_id INT NOT NULL REFERENCES checkout(bill_id) ON DELETE CASCADE,
    name    TEXT NOT NULL,
    price   NUMERIC(10,2) NOT NULL CHECK (price >= 0)
);

-- INDEX: speeds up "all items on a bill", which every bill lookup and total uses.
CREATE INDEX idx_cart_bill_id ON cart (bill_id);

-- VIEW: bill total and item count are derived, never stored, so they cannot go out of date.
CREATE VIEW bill_summary AS
SELECT c.bill_id, c.member_id, c.paid, c.method, c.payment_date,
       COUNT(ct.item_id)           AS item_count,
       COALESCE(SUM(ct.price), 0)  AS total
FROM checkout c
LEFT JOIN cart ct ON ct.bill_id = c.bill_id
GROUP BY c.bill_id, c.member_id, c.paid, c.method, c.payment_date;

-- TRIGGER: once a bill is paid its items are frozen, so a member can never be charged twice.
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

-- ---------------------------------------------------------------------------
-- Equipment (Room Contains Equipment). Needs the room table to exist first.
-- ---------------------------------------------------------------------------
CREATE TABLE equipment (
    equipment_id    SERIAL PRIMARY KEY,
    room_id         INT NOT NULL REFERENCES room(room_id),
    name            TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'Working'
                    CHECK (status IN ('Working', 'Needs Repair', 'Out of Service')),
    last_maintained DATE
);
