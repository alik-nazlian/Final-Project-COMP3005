# member stuff: registration, profile/goals, health, dashboard, PT booking, classes
# the booking + class rules are checked by the triggers in member_ddl.sql

from psycopg2 import errors


class MemberError(Exception):
    pass


def _trigger_message(e):
    return str(e).splitlines()[0]


# registration
def register_member(conn, first_name, last_name, email, phone, gender, date_of_birth):
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO members (first_name, last_name, email, phone, gender, date_of_birth) "
                        "VALUES (%s, %s, %s, %s, %s, %s) RETURNING member_id;",
                        (first_name, last_name, email, phone, gender, date_of_birth))
            member_id = cur.fetchone()[0]
        conn.commit()
        return member_id
    except errors.UniqueViolation:
        conn.rollback()
        raise MemberError("That email is already registered.")
    except errors.CheckViolation:
        conn.rollback()
        raise MemberError("Check the email format and gender (Male, Female or Other).")


def member_exists(conn, member_id):
    with conn.cursor() as cur:
        cur.execute("SELECT first_name FROM members WHERE member_id = %s;", (member_id,))
        row = cur.fetchone()
    return row[0] if row else None


# profile management
def update_profile(conn, member_id, email, phone):
    # None = keep whatever they had before
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE members SET email = COALESCE(%s, email), phone = COALESCE(%s, phone) "
                        "WHERE member_id = %s;", (email, phone, member_id))
            if cur.rowcount == 0:
                raise MemberError("No member with that ID.")
        conn.commit()
    except errors.UniqueViolation:
        conn.rollback()
        raise MemberError("That email is already used by another member.")
    except errors.CheckViolation:
        conn.rollback()
        raise MemberError("That email is not a valid format.")
    except MemberError:
        conn.rollback()
        raise


def set_goal(conn, member_id, target_weight, target_body_fat):
    # only one active goal at a time, so the old one gets abandoned
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE goals SET status = 'Abandoned' WHERE member_id = %s AND status = 'Active';",
                        (member_id,))
            cur.execute("INSERT INTO goals (member_id, target_weight, target_body_fat) "
                        "VALUES (%s, %s, %s) RETURNING goal_id;", (member_id, target_weight, target_body_fat))
            goal_id = cur.fetchone()[0]
        conn.commit()
        return goal_id
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise MemberError("No member with that ID.")
    except errors.CheckViolation:
        conn.rollback()
        raise MemberError("Give at least one target. Weight must be above 0 and body fat between 1 and 70.")


def complete_goal(conn, member_id):
    with conn.cursor() as cur:
        cur.execute("UPDATE goals SET status = 'Achieved' WHERE member_id = %s AND status = 'Active';",
                    (member_id,))
        if cur.rowcount == 0:
            conn.rollback()
            raise MemberError("You have no active goal.")
    conn.commit()


# health history
def log_health(conn, member_id, weight, height, heart_rate, body_fat):
    # always a new row, never overwrite old ones
    if weight is None and height is None and heart_rate is None and body_fat is None:
        raise MemberError("Enter at least one measurement.")
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO health (member_id, weight, height, heart_rate, body_fat) "
                        "VALUES (%s, %s, %s, %s, %s) RETURNING metric_id;",
                        (member_id, weight, height, heart_rate, body_fat))
            metric_id = cur.fetchone()[0]
        conn.commit()
        return metric_id
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise MemberError("No member with that ID.")
    except errors.CheckViolation:
        conn.rollback()
        raise MemberError("A value is out of range (heart rate 30-250, body fat 1-70, weight and height above 0).")
    except errors.NumericValueOutOfRange:
        conn.rollback()
        raise MemberError("A value is too large.")


def get_health_history(conn, member_id):
    with conn.cursor() as cur:
        cur.execute("SELECT recorded_at, weight, height, heart_rate, body_fat FROM health "
                    "WHERE member_id = %s ORDER BY recorded_at;", (member_id,))
        return cur.fetchall()


# dashboard
def get_dashboard(conn, member_id):
    with conn.cursor() as cur:
        cur.execute("SELECT first_name, last_name, weight, height, heart_rate, body_fat, last_recorded, "
                    "target_weight, target_body_fat, past_classes, upcoming_sessions "
                    "FROM member_dashboard WHERE member_id = %s;", (member_id,))
        row = cur.fetchone()
        if row is None:
            raise MemberError("No member with that ID.")
        cur.execute("SELECT 'PT session', p.session_id, p.session_name, p.session_date, p.start_time, "
                    "       p.end_time, p.room_id "
                    "FROM personal p WHERE p.member_id = %s AND p.session_date >= CURRENT_DATE "
                    "  AND p.status IN ('Scheduled', 'Rescheduled') "
                    "UNION ALL "
                    "SELECT 'Class', c.class_id, c.class_name, c.class_date, c.start_time, c.end_time, c.room_id "
                    "FROM register r JOIN classes c ON c.class_id = r.class_id "
                    "WHERE r.member_id = %s AND r.status = 'Registered' AND c.class_date >= CURRENT_DATE "
                    "  AND c.status IN ('Scheduled', 'Rescheduled') "
                    "ORDER BY 4, 5;", (member_id, member_id))
        upcoming = cur.fetchall()
    keys = ("first_name", "last_name", "weight", "height", "heart_rate", "body_fat", "last_recorded",
            "target_weight", "target_body_fat", "past_classes", "upcoming_count")
    dash = dict(zip(keys, row))
    dash["upcoming"] = upcoming
    return dash


# pt scheduling
def book_session(conn, member_id, trainer_id, room_id, session_name, date, start, end, price):
    # trigger checks if the trainer is free + no double booking
    if end <= start:
        raise MemberError("End time must be after start time.")
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO personal (member_id, trainer_id, room_id, session_name, start_time, "
                        "end_time, session_date, price) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                        "RETURNING session_id;",
                        (member_id, trainer_id, room_id, session_name, start, end, date, price))
            session_id = cur.fetchone()[0]
        conn.commit()
        return session_id
    except errors.RaiseException as e:  # from the trigger
        conn.rollback()
        raise MemberError(_trigger_message(e))
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise MemberError("No trainer or room with that ID.")
    except errors.CheckViolation:
        conn.rollback()
        raise MemberError("Price cannot be negative.")
    except errors.NumericValueOutOfRange:
        conn.rollback()
        raise MemberError("Price is too large (max 999.99).")


def reschedule_session(conn, member_id, session_id, date, start, end):
    if end <= start:
        raise MemberError("End time must be after start time.")
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE personal SET session_date = %s, start_time = %s, end_time = %s, "
                        "status = 'Rescheduled' WHERE session_id = %s AND member_id = %s "
                        "AND status IN ('Scheduled', 'Rescheduled');",
                        (date, start, end, session_id, member_id))
            if cur.rowcount == 0:
                raise MemberError("You have no active session with that ID.")
        conn.commit()
    except errors.RaiseException as e:
        conn.rollback()
        raise MemberError(_trigger_message(e))
    except MemberError:
        conn.rollback()
        raise


def cancel_session(conn, member_id, session_id):
    with conn.cursor() as cur:
        cur.execute("UPDATE personal SET status = 'Cancelled' WHERE session_id = %s AND member_id = %s "
                    "AND status IN ('Scheduled', 'Rescheduled');", (session_id, member_id))
        if cur.rowcount == 0:
            conn.rollback()
            raise MemberError("You have no active session with that ID.")
    conn.commit()


# class registration
def list_upcoming_classes(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT c.class_id, c.class_name, c.class_date, c.start_time, c.end_time, c.price, "
                    "       c.capacity - COUNT(r.member_id) "
                    "FROM classes c LEFT JOIN register r ON r.class_id = c.class_id AND r.status <> 'Cancelled' "
                    "WHERE c.class_date >= CURRENT_DATE AND c.status IN ('Scheduled', 'Rescheduled') "
                    "GROUP BY c.class_id ORDER BY c.class_date, c.start_time;")
        return cur.fetchall()


def register_for_class(conn, member_id, class_id):
    # if they cancelled before we just flip it back instead of inserting again
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM register WHERE member_id = %s AND class_id = %s;",
                        (member_id, class_id))
            row = cur.fetchone()
            if row is None:
                cur.execute("INSERT INTO register (member_id, class_id) VALUES (%s, %s);", (member_id, class_id))
            elif row[0] == "Cancelled":
                cur.execute("UPDATE register SET status = 'Registered', registered_at = now() "
                            "WHERE member_id = %s AND class_id = %s;", (member_id, class_id))
            else:
                raise MemberError("You are already registered for this class.")
        conn.commit()
    except errors.RaiseException as e:  # from the trigger
        conn.rollback()
        raise MemberError(_trigger_message(e))
    except errors.ForeignKeyViolation:
        conn.rollback()
        raise MemberError("No class with that ID.")
    except MemberError:
        conn.rollback()
        raise


def cancel_class_registration(conn, member_id, class_id):
    with conn.cursor() as cur:
        cur.execute("UPDATE register SET status = 'Cancelled' WHERE member_id = %s AND class_id = %s "
                    "AND status = 'Registered';", (member_id, class_id))
        if cur.rowcount == 0:
            conn.rollback()
            raise MemberError("You are not registered for that class.")
    conn.commit()
