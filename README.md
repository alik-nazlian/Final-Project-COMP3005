# Health and Fitness Club Management System

COMP 3005 final project. A command line app on PostgreSQL and Python (psycopg2) with three roles: members, trainers and admins.

## Team

- Members: Nabil Hersi
- Trainers: Alik Nazlian
- Admin: Adam Siad


## Setup

1. Install the driver: `pip install -r requirements.txt`
2. Set the connection. Defaults are in brackets.

   ```
   export DB_HOST=localhost      # [localhost]
   export DB_PORT=5433           # [5432]
   export DB_NAME=postgres       # [postgres]
   export DB_USER=postgres       # [postgres]
   export DB_PASSWORD='your password'
   ```

3. Build the database: `python setup_db.py`
   To wipe it and start over: `python setup_db.py reset`
4. Run the app: `python main.py`

`setup_db.py` runs the SQL files in the order they depend on each other. The member file is split at its "PART B" marker because Register and the member triggers need the trainer tables first.

## Files

| File | What it holds |
| --- | --- |
| `member_ddl.sql`, `member_dml.sql` | Members, Goals, Health, Room, Register, member triggers, dashboard view, and sample data |
| `trainer_ddl.sql`, `trainer_dml.sql` | Trainer, Availability, Classes, Personal, and sample data |
| `admin_ddl.sql`, `admin_dml.sql` | Admin, Checkout, Cart, Equipment, billing view, trigger and index, and sample data |
| `member.py`, `trainer.py`, `admin.py` | The operations. Each takes a database connection and raises a readable error when a rule is broken. |
| `member_menu.py`, `trainer_menu.py`, `admin_menu.py` | The menu for each role |
| `main.py` | Starts the app and picks the role |
| `setup_db.py` | Builds the database |

## What each role can do

**Member:** register, update profile, set and complete goals, log health metrics, view the dashboard, book, reschedule and cancel personal training, register for and cancel group classes.

**Trainer:** view, add, update and delete availability, view schedule, look up a member by name.

**Admin:**
- Billing: create a bill, add items, view it, pay it (card, debit or cash). A paid bill's items are locked.
- Rooms and classes: create, reschedule and cancel a class, and assign a room to a class or PT session. Rooms cannot be double booked, a class must fit the room, and the trainer must be available and free.
- Equipment: list equipment, report an issue, update its status.

## Database features

| Type | Name | Purpose |
| --- | --- | --- |
| View | `member_dashboard` | Latest health entry, goal and session counts for a member |
| View | `bill_summary` | Item count and total for each bill |
| Trigger | `trg_block_health_update` | Health history can only be added to, never edited |
| Trigger | `trg_class_registration` | Class full, cancelled, past, or member double booked |
| Trigger | `trg_pt_booking` | Trainer availability, trainer, room and member conflicts |
| Trigger | `cart_frozen_when_paid` | Stops changes to a paid bill |
| Index | `idx_one_active_goal` | One active goal per member |
| Index | `idx_health_member_time` | Fast lookup of the latest health entry |
| Index | `idx_cart_bill_id` | Fast lookup of a bill's items |
