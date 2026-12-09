# Health and Fitness Club Management System

COMP 3005 final project. A command line app on PostgreSQL and Python (psycopg2) with three roles: members, trainers and admins.

## DEMO VIDEO
https://drive.google.com/file/d/163s38txvaXxeq3f_KefJnTnfgkgBBrBK/view?usp=sharing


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

3. Build the database from the `app` folder: `cd app && python setup_db.py`
   To wipe it and start over: `python setup_db.py reset`
4. Run the app: `python main.py`

`setup_db.py` runs `sql/DDL.sql` then `sql/DML.sql`. Each file is already in dependency order (member part A, trainer, member part B, admin).

## Files

| File | What it holds |
| --- | --- |
| `sql/DDL.sql` | All tables, triggers, views and indexes (member, trainer, admin) |
| `sql/DML.sql` | Sample data for every table |
| `docs/ERD.pdf` | ER diagram |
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
