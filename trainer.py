import psycopg2
from psycopg2 import errors

class TrainerError(Exception):
    pass

# get a trainers availability 
def get_availability(conn, trainer_id):
    cursor = conn.cursor() # an object that allows us to execute SQL statments and retrieve their results

    try:
        query = "SELECT weekday, start_time, end_time FROM Availability WHERE trainer_id = %s"

        cursor.execute(query, (trainer_id, )) # putting a comma after trainer_id to pass as a tuple (trainer_id, ...)
        result = cursor.fetchall() # retriving rows 
        return result # return the list of retrived rows 

    except psycopg2.Error:
        conn.rollback()
        raise TrainerError("Unable to retrive availability.")

    finally: # close weather query was suceeded or not
        cursor.close()

def add_availability(conn, trainer_id, weekday, start_time, end_time):
    cursor = conn.cursor()

    try:
        # ranges will overlap when the existing availability starts before the new availability ends and 
        # the existing availabilit ends after the new avalability starts 
        query = "SELECT * FROM Availability WHERE trainer_id = %s AND weekday = %s AND start_time < %s and end_time > %s"
        cursor.execute(query, (trainer_id, weekday, end_time, start_time)) # put start_time then end_time because that's what we want to compare the inputs with 
        if cursor.fetchone() is not None: # if no overlap found - code continues to insert query 
            conn.rollback()
            raise TrainerError("Availability overlaps with an existing slot for this trainer")

        query = "INSERT into Availability (trainer_id, weekday, start_time, end_time) VALUES (%s, %s, %s, %s)"
        cursor.execute(query, (trainer_id, weekday, start_time, end_time,))
        conn.commit()

    except errors.ForeignKeyViolation:
        conn.rollback()
        raise TrainerError("No trainer exists with that ID")

    except errors.UniqueViolation:
        conn.rollback()
        raise TrainerError("Availability already exists")

    except (errors.CheckViolation, errors.InvalidDatetimeFormat):
        conn.rollback()
        raise TrainerError("invalid availability input")

    except psycopg2.Error:
        conn.rollback()
        raise TrainerError("Unable to add availability")

    finally:
        cursor.close()

def update_availability (conn, trainer_id, weekday, old_start_time, new_start_time, new_end_time):
   cursor = conn.cursor()


   try:
       # check if existing start time is before the new end time, the existing end time is after the new start time and exclude the original availability record
       query = "SELECT * FROM Availability WHERE trainer_id = %s AND weekday = %s and start_time < %s AND end_time > %s AND start_time != %s"
       cursor.execute(query, (trainer_id, weekday, new_end_time, new_start_time, old_start_time))
       if cursor.fetchone() is not None:
           conn.rollback()
           raise TrainerError("trainer availability already logged or overlaps with an existing slot")


       # change start and end time for the trainer on a specific weekday on that old start time
       query = "UPDATE Availability SET start_time = %s, end_time = %s WHERE trainer_id = %s AND weekday = %s AND start_time = %s"
       cursor.execute(query, (new_start_time, new_end_time, trainer_id, weekday, old_start_time))
       # if no rows updated (meaning counter stayed at 0) then nothing updated
       if cursor.rowcount == 0:
           conn.rollback()
           raise TrainerError("Availability record does not exist")
       conn.commit()


   except errors.UniqueViolation:
       conn.rollback()
       raise TrainerError("Availability already exists")


   except (errors.CheckViolation, errors.InvalidDatetimeFormat):
       conn.rollback()
       raise TrainerError("Invalid availability input")


   except psycopg2.Error:
       conn.rollback()
       raise TrainerError("Unable to update availability")


   finally:
       cursor.close()




def delete_availability (conn, trainer_id, weekday, start_time):
   cursor = conn.cursor()


   try:
       query = "DELETE FROM Availability WHERE trainer_id = %s AND weekday = %s AND start_time = %s"
       cursor.execute(query, (trainer_id, weekday, start_time))
       if cursor.rowcount == 0:
           conn.rollback()
           raise TrainerError("Availability does not exist")
       conn.commit()


   except errors.InvalidDatetimeFormat:
       conn.rollback()
       raise TrainerError("Invalid availability input")
  
   except psycopg2.Error:
       conn.rollback()
       raise TrainerError("Unable to delete availability")


   finally:
       cursor.close()


def get_schedule (conn, trainer_id):
   cursor = conn.cursor()


   try:
       # rename both attributes from Classes and Persinal so we can combine in one schedule
       # use UNION ALL instead of JOIN because we aren't trying to match a class with a trainer we want to display everything
       # only display booking that are coming up (not past) do that by combining the date and time of class to compare with current date and time
       # sort results in ascending order - soonest upcoming bookings followed by frther away
       query = """SELECT 'Class' AS booking_type,
                          class_id AS booking_id,
                          class_name AS booking_name,
                          NULL AS member_id,
                          class_date AS booking_date,
                          start_time,
                          end_time,
                          room_id,
                          status
                   FROM Classes WHERE trainer_id = %s AND class_date + start_time >= CURRENT_TIMESTAMP
              
                   UNION ALL
              
                   SELECT 'Personal' AS booking_type,
                           session_id AS booking_id,
                           session_name AS booking_name,
                           member_id,
                           session_date AS booking_date,
                           start_time,
                           end_time,
                           room_id,
                           status
                   FROM Personal WHERE trainer_id = %s AND session_date + start_time >= CURRENT_TIMESTAMP


                   ORDER BY booking_date, start_time
                   """
       cursor.execute(query, (trainer_id, trainer_id))
       result = cursor.fetchall()
       return result


   except psycopg2.Error:
       conn.rollback()
       raise TrainerError("Unable to access trainers schedule")


   finally:
       cursor.close()


def lookup_member (conn, trainer_id, first_name, last_name):
   cursor = conn.cursor()


   try:
       # select the members with their first and last name, their goals, and health
       # retrive only goals where status is active
       # retirve only the most recent health record
       # only allow access to members assigned to the trainer (class or personal)
       # use LOWER() for case-insensitive searching
       query = """SELECT Members.member_id,
                       Members.first_name,
                       Members.last_name,
                       Goals.target_weight,
                       Goals.target_body_fat,
                       Health.weight,
                       Health.height,
                       Health.heart_rate,
                       Health.body_fat,
                       Health.recorded_at
                   FROM Members
                   LEFT JOIN Goals
                       ON Members.member_id = Goals.member_id
                       AND Goals.status = 'Active'
                   LEFT JOIN Health
                       ON Members.member_id = Health.member_id
                       AND Health.recorded_at = (
                           SELECT MAX(Health.recorded_at)
                           FROM Health
                           WHERE Health.member_id = Members.member_id
                       )


                   WHERE Members.member_id IN (
                       SELECT Personal.member_id
                       FROM Personal
                       WHERE Personal.trainer_id = %s


                       UNION
                       SELECT Register.member_id
                       FROM Register
                       JOIN Classes
                           ON Register.class_id = Classes.class_id
                       WHERE Classes.trainer_id = %s
                   )
                   AND (LOWER(Members.first_name) = LOWER(%s)
                       AND LOWER(Members.last_name) = LOWER(%s))
               """
       cursor.execute(query, (trainer_id, trainer_id, first_name, last_name))
       result = cursor.fetchall()
       if not result:
           conn.rollback()
           raise TrainerError("No member found")
       return result


   except psycopg2.Error:
       conn.rollback()
       raise TrainerError("Unable to access member")


   finally:
       cursor.close()
