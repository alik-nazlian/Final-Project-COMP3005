"""
Admin operations for the Health and Fitness Club Management System.

Written against the group ER (Admin, Checkout, Cart, Equipment, and the teammates'
Room, Classes and Personal tables).

Operations
  Billing and Payment : create_bill, add_cart_item, pay_bill, get_bill
  Room Booking        : assign_room (for a class or a PT session, blocks double-booking)
  Class Management    : create_class, reschedule_class, cancel_class
  Equipment           : list_equipment, report_equipment_issue, update_equipment_status

Every function takes a psycopg2 connection. Business-rule failures raise AdminError
with a readable message, so the menu can show a clean failure case.

Matches the teammates' tables: start_time and end_time are TIME, class_date and
session_date are DATE, and status is a text column. Cancelled classes and sessions
do not hold a room.
"""
from psycopg2 import errors


class AdminError(Exception):
    """A business-rule or validation failure that should be shown to the admin."""


# ---------------------------------------------------------------- Billing
def create_bill(conn, member_id):
    """Open a new, unpaid bill for a member and return its bill_id."""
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
    """Add a charge to an unpaid bill. The trigger refuses changes to a paid bill."""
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
    except errors.RaiseException as e:      # raised by the cart trigger
        conn.rollback()
        raise AdminError(str(e).splitlines()[0])


def get_bill(conn, bill_id):
    """Return the bill summary and its items, or raise if the bill does not exist."""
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
    """Simulate a payment: mark the bill paid, record the method, date and approving admin."""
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


# ------------------------------------------------------------ Room booking
def _room_is_free(cur, room_id, date, start, end, skip_class=None, skip_session=None):
    """True if no active class or PT session uses this room during the given time."""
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
    """Lock the room row so two admins cannot book the same slot at the same moment."""
    cur.execute("SELECT capacity FROM room WHERE room_id = %s FOR UPDATE;", (room_id,))
    row = cur.fetchone()
    if row is None:
        raise AdminError("No room with that ID.")
    return row[0]


def assign_room(conn, kind, item_id, room_id):
    """Assign a room to a class (kind='class') or a PT session (kind='session')."""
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
    except AdminError:
        conn.rollback()
        raise


# -------------------------------------------------------- Class management
def create_class(conn, trainer_id, room_id, class_name, date, start, end, capacity, price):
    """Create a class. The room must have enough capacity and be free at that time."""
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
    """Move a class to a new date and time, as long as its room is free then. Sets status to Rescheduled."""
    if end <= start:
        raise AdminError("End time must be after start time.")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT room_id, status FROM classes WHERE class_id = %s FOR UPDATE;", (class_id,))
            row = cur.fetchone()
            if row is None:
                raise AdminError("No class with that ID.")
            room_id, status = row
            if status in ("Cancelled", "Completed"):
                raise AdminError("A %s class cannot be rescheduled." % status.lower())
            _lock_room(cur, room_id)
            if not _room_is_free(cur, room_id, date, start, end, skip_class=class_id):
                raise AdminError("That room is already booked during this time.")
            cur.execute("UPDATE classes SET class_date = %s, start_time = %s, end_time = %s, "
                        "status = 'Rescheduled' WHERE class_id = %s;", (date, start, end, class_id))
        conn.commit()
    except AdminError:
        conn.rollback()
        raise


def cancel_class(conn, class_id):
    """Cancel a class. It no longer holds its room, so the slot can be booked again."""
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


# --------------------------------------------------------------- Equipment
def list_equipment(conn, room_id=None):
    """Return equipment rows, optionally for one room."""
    with conn.cursor() as cur:
        if room_id is None:
            cur.execute("SELECT equipment_id, room_id, name, status, last_maintained "
                        "FROM equipment ORDER BY room_id, equipment_id;")
        else:
            cur.execute("SELECT equipment_id, room_id, name, status, last_maintained "
                        "FROM equipment WHERE room_id = %s ORDER BY equipment_id;", (room_id,))
        return cur.fetchall()


def report_equipment_issue(conn, equipment_id):
    """Flag a piece of equipment as needing repair."""
    return update_equipment_status(conn, equipment_id, "Needs Repair")


def update_equipment_status(conn, equipment_id, status):
    """Set the status. Marking it Working also records today as the last maintenance date."""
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
