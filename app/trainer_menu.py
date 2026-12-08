import psycopg2


from trainer import (
  TrainerError,
  get_availability,
  add_availability,
  update_availability,
  delete_availability,
  get_schedule,
  lookup_member
)


def trainer_menu (conn, trainer_id):
  while True:
      print("\n + + + + + TRAINER MENU + + + + + ")
      print("1. View Availability")
      print("2. Add Availability")
      print("3. Update Availability")
      print("4. Delete Availability")
      print("5. View Schedule")
      print("6. Member Lookup")
      print("0. Return to main menu")




      choice = input("Enter your choice: ").strip()
      print("\n")




      try:
          if choice == '1': # if chosen menu item is 1
              result = get_availability(conn, trainer_id) # access trainer availability from trainer.py get_availability function




              # loop through availability and print each row
              if not result:
                  print("No availability found")
              else:
                  print("Trainer's Availability: ")
                  for weekday, start_time, end_time in result:
                      print(f"{weekday}: {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")




          elif choice == '2':
              add_weekday = input("Enter desired weekday: ").strip().capitalize()
              add_start_time = input("Enter desired start time (HH:MM): ")
              add_end_time = input("Enter desired end time (HH:MM): ")
              add_availability(conn, trainer_id, add_weekday, add_start_time, add_end_time)


              print(f"New availability added: ID #{trainer_id}, {add_weekday}: {add_start_time} - {add_end_time}")
        
          elif choice == '3':
              weekday = input("Enter the weekday of existing availability: ").strip().capitalize()
              old_start_time = input("Enter original start time (HH:MM): ")
              new_start_time = input("Enter new start time (HH:MM): ")
              new_end_time = input("Enter new end time (HH:MM): ")
              update_availability (conn, trainer_id, weekday, old_start_time, new_start_time, new_end_time)


              print(f"Updated availability to: {weekday}: {new_start_time} - {new_end_time}")




          elif choice == '4':
              deleted_weekday = input("Enter weekday to delete: ").strip().capitalize()
              deleted_start_time = input("Enter start time to delete (HH:MM): ")
              delete_availability (conn, trainer_id, deleted_weekday, deleted_start_time)


              print(f"Deleted availability: ID #{trainer_id}, {deleted_weekday}: {deleted_start_time}")


          elif choice == '5':
              result = get_schedule (conn, trainer_id)


              if not result:
                  print("No schedule found")
              else:
                  print("Trainer's Schedule: ")
                  for booking_type, booking_id, booking_name, member_id, booking_date, start_time, end_time, room_id, status in result:
                   print(f"{booking_type} #{booking_id}: {booking_name}")
                   print(f"Date: {booking_date}")
                   print(f"Time: {start_time.strftime('%H:%M')} - {end_time.strftime('%H:%M')}")
                   print(f"Room: {room_id}")
                     
                   if member_id is not None:
                       print(f"Member ID: {member_id}")
                      
                   print(f"Status: {status}")
                   print()
                  


          elif choice == '6':
              first_name = input("Enter members first name: ").strip()
              last_name = input("Enter members last name: ").strip()
              result = lookup_member (conn, trainer_id, first_name, last_name)
              
              print("Member information: ")
              for member_id, first_name, last_name, target_weight, target_body_fat, weight, height, heart_rate, body_fat, recorded_at in result:
                   print(f"Member ID: {member_id}")
                   print(f"Name: {first_name} {last_name}")


                   print("\nLatest Health Metrics: ")
                   print(f"Weight: {weight}")
                   print(f"Height: {height}")
                   print(f"Heart rate: {heart_rate}")
                   print(f"Body fat: {body_fat}")
                   print(f"recorded at: {recorded_at.strftime('%Y-%m-%d %H:%M') if recorded_at is not None else 'N/A'}")
                  
                   print("\nCurrent Goals")
                   print(f"Target weight: {target_weight}")
                   print(f"Target body fat: {target_body_fat}")
                   print()
                  
        
          elif choice == '0':
              return
          else:
              print("Invalid choice, please enter a valid menu option")


      # if an error is caught - print it
      except TrainerError as error:
          print(error)

