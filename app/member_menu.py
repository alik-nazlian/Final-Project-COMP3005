# member menu, run with: python member_menu.py
# or from main: member_menu.run(conn)

import os
from datetime import datetime
from decimal import Decimal, InvalidOperation

import psycopg2

import member
from member import MemberError


# input helpers
def ask(prompt):
    # ctrl+d just exits instead of crashing
    try:
        return input(prompt).strip()
    except EOFError:
        raise KeyboardInterrupt


def ask_int(prompt):
    while True:
        try:
            return int(ask(prompt))
        except ValueError:
            print("  Please enter a whole number.")


def ask_text(prompt):
    while True:
        value = ask(prompt)
        if value:
            return value
        print("  This cannot be empty.")


def ask_number(prompt, optional=False):
    # blank = None if optional
    while True:
        value = ask(prompt)
        if optional and not value:
            return None
        try:
            return Decimal(value)
        except InvalidOperation:
            print("  Please enter a number like 72.5.")


def ask_date(prompt):
    while True:
        try:
            return datetime.strptime(ask(prompt + " (YYYY-MM-DD): "), "%Y-%m-%d").date()
        except ValueError:
            print("  Use the format YYYY-MM-DD, for example 2026-12-01.")


def ask_time(prompt):
    while True:
        try:
            return datetime.strptime(ask(prompt + " (HH:MM, 24 hour): "), "%H:%M").time()
        except ValueError:
            print("  Use the format HH:MM, for example 14:30.")


def show_result(conn, action):
    try:
        return action()
    except MemberError as e:
        print("  Failed: %s" % e)
    except psycopg2.Error as e:
        conn.rollback()  # otherwise the next command fails too
        print("  Database error: %s" % str(e).splitlines()[0])
    return None


def fmt(value):
    return "-" if value is None else str(value)


# registration
def register(conn):
    print("\n--- Register ---")
    first = ask_text("First name: ")
    last = ask_text("Last name: ")
    email = ask_text("Email: ")
    phone = ask("Phone (optional): ") or None
    gender = ask("Gender (Male, Female or Other, optional): ").capitalize() or None
    dob = ask_date("Date of birth")
    member_id = show_result(conn, lambda: member.register_member(conn, first, last, email, phone, gender, dob))
    if member_id:
        print("  Welcome %s! Your member ID is %d." % (first, member_id))
    return member_id


# dashboard
def show_dashboard(conn, member_id):
    d = show_result(conn, lambda: member.get_dashboard(conn, member_id))
    if not d:
        return
    print("\n--- Dashboard: %s %s ---" % (d["first_name"], d["last_name"]))
    print("  Latest stats (%s)" % fmt(d["last_recorded"]))
    print("    Weight %s | Height %s | Heart rate %s | Body fat %s"
          % (fmt(d["weight"]), fmt(d["height"]), fmt(d["heart_rate"]), fmt(d["body_fat"])))
    print("  Active goal: weight %s | body fat %s" % (fmt(d["target_weight"]), fmt(d["target_body_fat"])))
    print("  Classes attended: %d" % d["past_classes"])
    print("  Upcoming sessions: %d" % d["upcoming_count"])
    for kind, item_id, name, date, start, end, room in d["upcoming"]:
        print("    %-10s #%-3d %-20s %s %s-%s  room %d" % (kind, item_id, name, date, start, end, room))


# profile/goals
def profile_menu(conn, member_id):
    while True:
        print("\n--- Profile and goals ---")
        print("1. Update email or phone")
        print("2. Set a new goal")
        print("3. Mark current goal as achieved")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            email = ask("New email (blank to keep): ") or None
            phone = ask("New phone (blank to keep): ") or None
            if show_result(conn, lambda: (member.update_profile(conn, member_id, email, phone), True)[1]):
                print("  Profile updated.")
        elif choice == "2":
            weight = ask_number("Target weight in kg (blank to skip): ", optional=True)
            body_fat = ask_number("Target body fat % (blank to skip): ", optional=True)
            if show_result(conn, lambda: member.set_goal(conn, member_id, weight, body_fat)):
                print("  New goal set.")
        elif choice == "3":
            if show_result(conn, lambda: (member.complete_goal(conn, member_id), True)[1]):
                print("  Goal marked as achieved.")
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# health
def health_menu(conn, member_id):
    while True:
        print("\n--- Health ---")
        print("1. Log new measurements")
        print("2. View history")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            weight = ask_number("Weight in kg (blank to skip): ", optional=True)
            height = ask_number("Height in cm (blank to skip): ", optional=True)
            heart = ask_number("Resting heart rate (blank to skip): ", optional=True)
            body_fat = ask_number("Body fat % (blank to skip): ", optional=True)
            heart = int(heart) if heart is not None else None
            if show_result(conn, lambda: member.log_health(conn, member_id, weight, height, heart, body_fat)):
                print("  Saved.")
        elif choice == "2":
            rows = member.get_health_history(conn, member_id)
            if not rows:
                print("  No entries yet.")
            for recorded, weight, height, heart, body_fat in rows:
                print("  %s  weight %-7s height %-7s heart %-4s body fat %s"
                      % (str(recorded)[:16], fmt(weight), fmt(height), fmt(heart), fmt(body_fat)))
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# pt sessions
def sessions_menu(conn, member_id):
    while True:
        print("\n--- PT sessions ---")
        print("1. Book a session")
        print("2. Reschedule a session")
        print("3. Cancel a session")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            trainer_id = ask_int("Trainer ID: ")
            room_id = ask_int("Room ID: ")
            name = ask_text("Session name: ")
            date = ask_date("Date")
            start = ask_time("Start time")
            end = ask_time("End time")
            price = ask_number("Price: ")
            session_id = show_result(conn, lambda: member.book_session(
                conn, member_id, trainer_id, room_id, name, date, start, end, price))
            if session_id:
                print("  Booked session %d." % session_id)
        elif choice == "2":
            session_id = ask_int("Session ID: ")
            date = ask_date("New date")
            start = ask_time("New start time")
            end = ask_time("New end time")
            if show_result(conn, lambda: (member.reschedule_session(conn, member_id, session_id, date, start, end),
                                    True)[1]):
                print("  Session %d rescheduled." % session_id)
        elif choice == "3":
            session_id = ask_int("Session ID: ")
            if show_result(conn, lambda: (member.cancel_session(conn, member_id, session_id), True)[1]):
                print("  Session %d cancelled." % session_id)
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# classes
def classes_menu(conn, member_id):
    while True:
        print("\n--- Group classes ---")
        print("1. See upcoming classes")
        print("2. Register for a class")
        print("3. Cancel a registration")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            rows = member.list_upcoming_classes(conn)
            if not rows:
                print("  No upcoming classes.")
            for class_id, name, date, start, end, price, spots in rows:
                print("  #%-3d %-20s %s %s-%s  $%s  %d spots left" % (class_id, name, date, start, end, price, spots))
        elif choice == "2":
            class_id = ask_int("Class ID: ")
            if show_result(conn, lambda: (member.register_for_class(conn, member_id, class_id), True)[1]):
                print("  Registered for class %d." % class_id)
        elif choice == "3":
            class_id = ask_int("Class ID: ")
            if show_result(conn, lambda: (member.cancel_class_registration(conn, member_id, class_id), True)[1]):
                print("  Registration for class %d cancelled." % class_id)
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# entry point
def member_home(conn, member_id):
    while True:
        print("\n + + + Member menu (ID %d) + + + " % member_id)
        print("1. Dashboard")
        print("2. Profile and goals")
        print("3. Health")
        print("4. PT sessions")
        print("5. Group classes")
        print("0. Log out")
        choice = ask("Choose: ")
        if choice == "1":
            show_dashboard(conn, member_id)
        elif choice == "2":
            profile_menu(conn, member_id)
        elif choice == "3":
            health_menu(conn, member_id)
        elif choice == "4":
            sessions_menu(conn, member_id)
        elif choice == "5":
            classes_menu(conn, member_id)
        elif choice == "0":
            return
        else:
            print("  Not an option.")


def run(conn):
    try:
        while True:
            print("\n + + Member + + ")
            print("1. Register as a new member")
            print("2. Log in with member ID")
            print("0. Exit")
            choice = ask("Choose: ")
            if choice == "1":
                member_id = register(conn)
                if member_id:
                    member_home(conn, member_id)
            elif choice == "2":
                member_id = ask_int("Member ID: ")
                name = member.member_exists(conn, member_id)
                if name:
                    print("  Hi %s." % name)
                    member_home(conn, member_id)
                else:
                    print("  No member with that ID.")
            elif choice == "0":
                break
            else:
                print("  Not an option.")
    except KeyboardInterrupt:
        print()
    print("Goodbye.")


def connect():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "postgres"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
    )


if __name__ == "__main__":
    connection = connect()
    try:
        run(connection)
    finally:
        connection.close()
