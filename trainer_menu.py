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
       print("\n         TRAINER MENU         ")
       print("1. View Availability")
       print("2. Add Availability")
       print("3. Update Availability")
       print("4. Delete Availability")
       print("5. View Schedule")
       print("6. Member Lookup")
       print("0. Return to main menu")


       choice = input("Enter your choice: ").strip()


       try:
           if choice == '1': # if chosen menu item is 1
               result = get_availability(conn, trainer_id) # access trainer availability from trainer.py get_availability function


               # loop through availability and print each row
               if not result:
                   print("No availability found")
               else:
                   print("Trainer's Availability: ")
                   for row in result:
                       print(row)


           elif choice == '2':
               add_weekday = input("Enter desired weekday: ").strip().capitalize()
               add_start_time = input("Enter desired start time: ")
               add_end_time = input("Enter desired end time: ")
               add_availability(conn, trainer_id, add_weekday, add_start_time, add_end_time)

               print("New availability added: ", trainer_id, add_weekday, add_start_time, add_end_time)
          
           elif choice == '3':
               weekday = input("Enter the weekdy of existing availability: ").strip().capitalize()
               old_start_time = input("Enter original start time: ")
               new_start_time = input("Enter new start time: ")
               new_end_time = input("Enter new end time: ")
               update_availability (conn, trainer_id, weekday, old_start_time, new_start_time, new_end_time)

               print("Updated availability to: ", weekday, new_start_time, new_end_time)


           elif choice == '4':
               deleted_weekday = input("Enter weekday to delete: ").strip().capitalize()
               deleted_start_time = input("Enter start time to delete: ")
               delete_availability (conn, trainer_id, deleted_weekday, deleted_start_time)

               print("Deleted availability: ", trainer_id, deleted_weekday, deleted_start_time)

           elif choice == '5':
               result = get_schedule (conn, trainer_id)

               if not result:
                   print("No schedule found")
               else:
                   print("Trainer's Schedule: ")
                   for row in result:
                       print(row)

           elif choice == '6':
               first_name = input("Enter members first name: ").strip()
               last_name = input("Enter members last name: ").strip()
               result = lookup_member (conn, trainer_id, first_name, last_name)

               print("Member information: ")
               for row in result:
                   print(row)
          
           elif choice == '0':
               return
           else:
               print("Invalid choice, please enter a valid menu option")

       # if an error is caught - print it
       except TrainerError as error:
           print(error)
