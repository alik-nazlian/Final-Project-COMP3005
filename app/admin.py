# admin stuff: billing, room booking, class management, equipment
# every function takes the db connection and raises AdminError with a readable
# message when a rule is broken, so the menu can just print it
from psycopg2 import errors


class AdminError(Exception):
    pass


# billing
def create_bill(conn, member_id):
    # new unpaid bill, returns the bill_id
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO checkout (member_id) VALUES (%s) RETURNING bill_id;", (member_id,))
            bill_id = cur.fetchone()[0]
        conn.commit()
        return bill_id
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise AdminError("No member with that ID.")


def add_cart_item(conn, bill_id, name, price):
    # the trigger blocks this if the bill is already paid
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO cart (bill_id, name, price) VALUES (%s, %s, %s) RETURNING item_id;",
                        (bill_id, name, price))
            item_id = cur.fetchone()[0]
        conn.commit()
        return item_id
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise AdminError("No bill with that ID.")
    except errors.CheckViolation:
        conn.rollback()
        raise AdminError("The price cannot be negative.")
    except errors.RaiseException as e:  # from the cart trigger
        conn.rollback()
        raise AdminError(str(e).splitlines()[0])


def get_bill(conn, bill_id):
    # bill info from the view plus its items
    with conn.cursor() as cur:
        cur.execute("SELECT bill_id, member_id, paid, method, payment_date, item_count, total "
                    "FROM bill_summary WHERE bill_id = %s;", (bill_id,))
        row = cur.fetchone()
        if row is None:
            raise AdminError("No bill with that ID.")
        cur.execute("SELECT item_id, name, price FROM cart WHERE bill_id = %s ORDER BY item_id;", (bill_id,))
        items = cur.fetchall()
    keys = ("bill_id", "member_id", "paid", "method", "payment_date", "item_count", "total")
    bill = dict(zip(keys, row))
    bill["items"] = items
    return bill


def pay_bill(conn, bill_id, admin_id, method):
    # no real payment, just marks the bill paid with the method, date and admin
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT paid FROM checkout WHERE bill_id = %s FOR UPDATE;", (bill_id,))
            row = cur.fetchone()
            if row is None:
                raise AdminError("No bill with that ID.")
            if row[0]:
                raise AdminError("This bill is already paid.")
            cur.execute("SELECT COUNT(*) FROM cart WHERE bill_id = %s;", (bill_id,))
            if cur.fetchone()[0] == 0:
                raise AdminError("This bill has no items, so there is nothing to pay.")
            cur.execute("UPDATE checkout SET paid = TRUE, method = %s, payment_date = now(), admin_id = %s "
                        "WHERE bill_id = %s;", (method, admin_id, bill_id))
        conn.commit()
    except errors.CheckViolation:
        conn.rollback()
        raise AdminError("Payment method must be CARD, DEBIT or CASH.")
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise AdminError("No admin with that ID.")
    except AdminError:
        conn.rollback()
        raise


# room booking
def _room_is_free(cur, room_id, date, start, end, skip_class=None, skip_session=None):
    # true if no class or PT session (that isn't cancelled) is using the room then
    cur.execute(
        "SELECT EXISTS (SELECT 1 FROM classes WHERE room_id = %s AND class_date = %s "
        "               AND status <> 'Cancelled' "
        "               AND start_time < %s AND end_time > %s AND class_id IS DISTINCT FROM %s) "
        "    OR EXISTS (SELECT 1 FROM personal WHERE room_id = %s AND session_date = %s "
        "               AND status <> 'Cancelled' "
        "               AND start_time < %s AND end_time > %s AND session_id IS DISTINCT FROM %s);",
        (room_id, date, end, start, skip_class, room_id, date, end, start, skip_session))
    return not cur.fetchone()[0]


def _lock_room(cur, room_id):
    # lock the room row so two admins can't book the same slot at once
    cur.execute("SELECT capacity FROM room WHERE room_id = %s FOR UPDATE;", (room_id,))
    row = cur.fetchone()
    if row is None:
        raise AdminError("No room with that ID.")
    return row[0]


def _trainer_problem(cur, trainer_id, date, start, end, skip_class=None):
    # returns a message if the trainer isn't available or is already booked, otherwise None
    cur.execute("SELECT EXISTS (SELECT 1 FROM availability WHERE trainer_id = %s "
                "AND weekday = TO_CHAR(%s::date, 'FMDay') AND start_time <= %s AND end_time >= %s);",
                (trainer_id, date, start, end))
    if not cur.fetchone()[0]:
        return "That trainer is not available at that time."
    cur.execute(
        "SELECT EXISTS (SELECT 1 FROM classes WHERE trainer_id = %s AND class_date = %s "
        "               AND status IN ('Scheduled', 'Rescheduled') "
        "               AND start_time < %s AND end_time > %s AND class_id IS DISTINCT FROM %s) "
        "    OR EXISTS (SELECT 1 FROM personal WHERE trainer_id = %s AND session_date = %s "
        "               AND status IN ('Scheduled', 'Rescheduled') "
        "               AND start_time < %s AND end_time > %s);",
        (trainer_id, date, end, start, skip_class, trainer_id, date, end, start))
    if cur.fetchone()[0]:
        return "That trainer is already booked at that time."
    return None


def assign_room(conn, kind, item_id, room_id):
    # kind is 'class' or 'session'
    if kind not in ("class", "session"):
        raise AdminError("Kind must be 'class' or 'session'.")
    try:
        with conn.cursor() as cur:
            room_capacity = _lock_room(cur, room_id)
            if kind == "class":
                cur.execute("SELECT class_date, start_time, end_time, capacity, status FROM classes "
                            "WHERE class_id = %s FOR UPDATE;", (item_id,))
                row = cur.fetchone()
                if row is None:
                    raise AdminError("No class with that ID.")
                date, start, end, class_capacity, status = row
                if status in ("Cancelled", "Completed"):
                    raise AdminError("A %s class cannot be moved to another room." % status.lower())
                if class_capacity > room_capacity:
                    raise AdminError("Class capacity (%d) is larger than the room capacity (%d)."
                                     % (class_capacity, room_capacity))
                if not _room_is_free(cur, room_id, date, start, end, skip_class=item_id):
                    raise AdminError("That room is already booked during this time.")
                cur.execute("UPDATE classes SET room_id = %s WHERE class_id = %s;", (room_id, item_id))
            else:
                cur.execute("SELECT session_date, start_time, end_time, status FROM personal "
                            "WHERE session_id = %s FOR UPDATE;", (item_id,))
                row = cur.fetchone()
                if row is None:
                    raise AdminError("No session with that ID.")
                date, start, end, status = row
                if status in ("Cancelled", "Completed", "No Show"):
                    raise AdminError("A %s session cannot be moved to another room." % status.lower())
                if not _room_is_free(cur, room_id, date, start, end, skip_session=item_id):
                    raise AdminError("That room is already booked during this time.")
                cur.execute("UPDATE personal SET room_id = %s WHERE session_id = %s;", (room_id, item_id))
        conn.commit()
    except errors.RaiseException as e:  # nabil's PT booking trigger
        conn.rollback()
        raise AdminError(str(e).splitlines()[0])
    except AdminError:
        conn.rollback()
        raise


# class management
def create_class(conn, trainer_id, room_id, class_name, date, start, end, capacity, price):
    # room has to fit the class and be free, trainer has to be available and not booked
    if end <= start:
        raise AdminError("End time must be after start time.")
    if capacity <= 1:
        raise AdminError("A group class needs a capacity of at least 2.")
    try:
        with conn.cursor() as cur:
            room_capacity = _lock_room(cur, room_id)
            if capacity > room_capacity:
                raise AdminError("Class capacity (%d) is larger than the room capacity (%d)."
                                 % (capacity, room_capacity))
            if not _room_is_free(cur, room_id, date, start, end):
                raise AdminError("That room is already booked during this time.")
            problem = _trainer_problem(cur, trainer_id, date, start, end)
            if problem:
                raise AdminError(problem)
            cur.execute("INSERT INTO classes (trainer_id, room_id, class_name, start_time, end_time, "
                        "class_date, capacity, price) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                        "RETURNING class_id;",
                        (trainer_id, room_id, class_name, start, end, date, capacity, price))
            class_id = cur.fetchone()[0]
        conn.commit()
        return class_id
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise AdminError("No trainer (or room) with that ID.")
    except errors.CheckViolation:
        conn.rollback()
        raise AdminError("Price cannot be negative.")
    except errors.NumericValueOutOfRange:
        conn.rollback()
        raise AdminError("Price is too large (max 999.99).")
    except AdminError:
        conn.rollback()
        raise


def reschedule_class(conn, class_id, date, start, end):
    # moves the class and sets the status to Rescheduled, room and trainer still have to be free
    if end <= start:
        raise AdminError("End time must be after start time.")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT room_id, status, trainer_id FROM classes WHERE class_id = %s FOR UPDATE;",
                        (class_id,))
            row = cur.fetchone()
            if row is None:
                raise AdminError("No class with that ID.")
            room_id, status, trainer_id = row
            if status in ("Cancelled", "Completed"):
                raise AdminError("A %s class cannot be rescheduled." % status.lower())
            _lock_room(cur, room_id)
            if not _room_is_free(cur, room_id, date, start, end, skip_class=class_id):
                raise AdminError("That room is already booked during this time.")
            problem = _trainer_problem(cur, trainer_id, date, start, end, skip_class=class_id)
            if problem:
                raise AdminError(problem)
            cur.execute("UPDATE classes SET class_date = %s, start_time = %s, end_time = %s, "
                        "status = 'Rescheduled' WHERE class_id = %s;", (date, start, end, class_id))
        conn.commit()
    except AdminError:
        conn.rollback()
        raise


def cancel_class(conn, class_id):
    # cancelled classes don't hold the room anymore so the slot can be booked again
    with conn.cursor() as cur:
        cur.execute("SELECT status FROM classes WHERE class_id = %s FOR UPDATE;", (class_id,))
        row = cur.fetchone()
        if row is None:
            conn.rollback()
            raise AdminError("No class with that ID.")
        if row[0] in ("Cancelled", "Completed"):
            conn.rollback()
            raise AdminError("This class is already %s." % row[0].lower())
        cur.execute("UPDATE classes SET status = 'Cancelled' WHERE class_id = %s;", (class_id,))
    conn.commit()


# equipment
def list_equipment(conn, room_id=None):
    # all equipment, or just one room's
    with conn.cursor() as cur:
        if room_id is None:
            cur.execute("SELECT equipment_id, room_id, name, status, last_maintained "
                        "FROM equipment ORDER BY room_id, equipment_id;")
        else:
            cur.execute("SELECT equipment_id, room_id, name, status, last_maintained "
                        "FROM equipment WHERE room_id = %s ORDER BY equipment_id;", (room_id,))
        return cur.fetchall()


def report_equipment_issue(conn, equipment_id):
    # flags it as needs repair
    return update_equipment_status(conn, equipment_id, "Needs Repair")


def update_equipment_status(conn, equipment_id, status):
    # setting it back to Working also updates last_maintained to today
    if status not in ("Working", "Needs Repair", "Out of Service"):
        raise AdminError("Status must be Working, Needs Repair or Out of Service.")
    with conn.cursor() as cur:
        cur.execute("UPDATE equipment SET status = %s, "
                    "last_maintained = CASE WHEN %s = 'Working' THEN CURRENT_DATE ELSE last_maintained END "
                    "WHERE equipment_id = %s;", (status, status, equipment_id))
        if cur.rowcount == 0:
            conn.rollback()
            raise AdminError("No equipment with that ID.")
    conn.commit()
