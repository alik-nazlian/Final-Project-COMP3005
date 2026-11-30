"""
Admin menu for the Health and Fitness Club Management System.

Run on its own:   python admin_menu.py
Or from the main program:   import admin_menu; admin_menu.run(conn)

Connection settings come from environment variables (defaults in brackets):
DB_HOST [localhost], DB_PORT [5432], DB_NAME [postgres], DB_USER [postgres], DB_PASSWORD.
"""
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation

import psycopg2

import admin
from admin import AdminError


# ------------------------------------------------------------ input helpers
def ask(prompt):
    """Read a line. Ending the input (Ctrl+D) leaves the menu cleanly."""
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


def ask_price(prompt):
    while True:
        try:
            return Decimal(ask(prompt))
        except InvalidOperation:
            print("  Please enter a number like 25.00.")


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


def show_result(action):
    """Run an admin action and print either its result or the reason it failed."""
    try:
        return action()
    except AdminError as e:
        print("  Failed: %s" % e)
    except psycopg2.Error as e:
        print("  Database error: %s" % str(e).splitlines()[0])
    return None


# ----------------------------------------------------------------- billing
def print_bill(bill):
    state = "PAID by %s on %s" % (bill["method"], bill["payment_date"]) if bill["paid"] else "UNPAID"
    print("  Bill %d | member %d | %s" % (bill["bill_id"], bill["member_id"], state))
    for item_id, name, price in bill["items"]:
        print("    #%d  %-30s %8.2f" % (item_id, name, price))
    print("    Total: %.2f (%d items)" % (bill["total"], bill["item_count"]))


def billing_menu(conn):
    while True:
        print("\n--- Billing ---")
        print("1. Create a bill for a member")
        print("2. Add an item to a bill")
        print("3. View a bill")
        print("4. Pay a bill")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            member_id = ask_int("Member ID: ")
            bill_id = show_result(lambda: admin.create_bill(conn, member_id))
            if bill_id:
                print("  Created bill %d." % bill_id)
        elif choice == "2":
            bill_id = ask_int("Bill ID: ")
            name = ask_text("Item name: ")
            price = ask_price("Price: ")
            item_id = show_result(lambda: admin.add_cart_item(conn, bill_id, name, price))
            if item_id:
                print("  Added item %d to bill %d." % (item_id, bill_id))
        elif choice == "3":
            bill_id = ask_int("Bill ID: ")
            bill = show_result(lambda: admin.get_bill(conn, bill_id))
            if bill:
                print_bill(bill)
        elif choice == "4":
            bill_id = ask_int("Bill ID: ")
            admin_id = ask_int("Your admin ID: ")
            method = ask("Method (CARD, DEBIT or CASH): ").upper()
            if show_result(lambda: (admin.pay_bill(conn, bill_id, admin_id, method), True)[1]):
                print("  Bill %d is now paid." % bill_id)
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# ------------------------------------------------------- rooms and classes
def classes_menu(conn):
    while True:
        print("\n--- Rooms and classes ---")
        print("1. Create a class")
        print("2. Reschedule a class")
        print("3. Cancel a class")
        print("4. Assign a room to a class or PT session")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            trainer_id = ask_int("Trainer ID: ")
            room_id = ask_int("Room ID: ")
            name = ask_text("Class name: ")
            date = ask_date("Date")
            start = ask_time("Start time")
            end = ask_time("End time")
            capacity = ask_int("Capacity: ")
            price = ask_price("Price: ")
            class_id = show_result(lambda: admin.create_class(
                conn, trainer_id, room_id, name, date, start, end, capacity, price))
            if class_id:
                print("  Created class %d." % class_id)
        elif choice == "2":
            class_id = ask_int("Class ID: ")
            date = ask_date("New date")
            start = ask_time("New start time")
            end = ask_time("New end time")
            if show_result(lambda: (admin.reschedule_class(conn, class_id, date, start, end), True)[1]):
                print("  Class %d rescheduled." % class_id)
        elif choice == "3":
            class_id = ask_int("Class ID: ")
            if show_result(lambda: (admin.cancel_class(conn, class_id), True)[1]):
                print("  Class %d cancelled. Its room is free again." % class_id)
        elif choice == "4":
            kind = ask("Is it a class or a session? ").lower()
            item_id = ask_int("Class ID or session ID: ")
            room_id = ask_int("Room ID: ")
            if show_result(lambda: (admin.assign_room(conn, kind, item_id, room_id), True)[1]):
                print("  Room %d assigned." % room_id)
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# --------------------------------------------------------------- equipment
def print_equipment(rows):
    if not rows:
        print("  No equipment found.")
        return
    print("  %-4s %-5s %-28s %-15s %s" % ("ID", "Room", "Name", "Status", "Last maintained"))
    for equipment_id, room_id, name, status, last in rows:
        print("  %-4d %-5d %-28s %-15s %s" % (equipment_id, room_id, name, status, last or "never"))


def equipment_menu(conn):
    while True:
        print("\n--- Equipment ---")
        print("1. List all equipment")
        print("2. List equipment in one room")
        print("3. Report an issue (needs repair)")
        print("4. Update equipment status")
        print("0. Back")
        choice = ask("Choose: ")
        if choice == "1":
            print_equipment(admin.list_equipment(conn))
        elif choice == "2":
            print_equipment(admin.list_equipment(conn, ask_int("Room ID: ")))
        elif choice == "3":
            equipment_id = ask_int("Equipment ID: ")
            if show_result(lambda: (admin.report_equipment_issue(conn, equipment_id), True)[1]):
                print("  Equipment %d marked as needs repair." % equipment_id)
        elif choice == "4":
            equipment_id = ask_int("Equipment ID: ")
            print("  1. Working   2. Needs Repair   3. Out of Service")
            status = {"1": "Working", "2": "Needs Repair", "3": "Out of Service"}.get(ask("  Choose: "))
            if status is None:
                print("  Not an option.")
            elif show_result(lambda: (admin.update_equipment_status(conn, equipment_id, status), True)[1]):
                print("  Equipment %d is now: %s." % (equipment_id, status))
        elif choice == "0":
            return
        else:
            print("  Not an option.")


# -------------------------------------------------------------- entry point
def run(conn):
    """Main admin menu loop."""
    try:
        while True:
            print("\n=== Admin menu ===")
            print("1. Billing")
            print("2. Rooms and classes")
            print("3. Equipment")
            print("0. Exit")
            choice = ask("Choose: ")
            if choice == "1":
                billing_menu(conn)
            elif choice == "2":
                classes_menu(conn)
            elif choice == "3":
                equipment_menu(conn)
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
