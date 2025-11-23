import mysql.connector
import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus
import random

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'railway_reservation'
}

def get_connection():
    """Establish database connection"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def get_engine():
    """Get SQLAlchemy engine for pandas operations"""
    try:
        # URL encode the password to handle special characters
        password = quote_plus(DB_CONFIG['password'])
        engine = create_engine(f"mysql+mysqlconnector://{DB_CONFIG['user']}:{password}@{DB_CONFIG['host']}/{DB_CONFIG['database']}")
        return engine
    except Exception as e:
        print(f"Error creating engine: {e}")
        return None

def initialize_database():
    """Initialize database and create tables if they don't exist"""
    try:
        #  create the database
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        cursor.close()
        conn.close()
        
        # create the tables
        conn = get_connection()
        if not conn:
            return
        
        cursor = conn.cursor()
        
        # Table for storing train information
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS traindetail (
                tname VARCHAR(100),
                tno INT PRIMARY KEY,
                ac1 INT,
                ac2 INT,
                ac3 INT,
                slp INT
            )
        """)
        
        # Table for storing reservation details
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reservationdetail (
                pnr INT PRIMARY KEY AUTO_INCREMENT,
                tno INT,
                pname VARCHAR(100),
                age INT,
                gndr VARCHAR(10),
                noofpas INT,
                cls VARCHAR(20),
                amt INT,
                status VARCHAR(20)
            )
        """)
        
        # Table for storing passenger information
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS passengers (
                pname VARCHAR(100),
                age INT,
                gndr VARCHAR(10),
                tno INT,
                pnr INT,
                status VARCHAR(20)
            )
        """)
        
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully!\n")
        
    except Exception as e:
        print(f"Error initializing database: {e}")

def add_train():
    """Function to add new train to the database using pandas"""
    print("\n" + "="*60)
    print("ADD TRAIN DETAILS")
    print("="*60)
    
    try:
        tname = input("Enter train name: ")
        tno = int(input("Enter train number: "))
        ac1 = int(input("Enter number of AC 1 class seats: "))
        ac2 = int(input("Enter number of AC 2 class seats: "))
        ac3 = int(input("Enter number of AC 3 class seats: "))
        slp = int(input("Enter number of Sleeper class seats: "))
        
        engine = get_engine()
        if not engine:
            return
        
        # Read existing trains
        df_trains = pd.read_sql("SELECT * FROM traindetail WHERE tno = %s" % tno, engine)
        
        if not df_trains.empty:
            print(f"\nTrain number {tno} already exists!")
        else:
            # Create DataFrame and insert
            new_train = pd.DataFrame([{
                'tname': tname,
                'tno': tno,
                'ac1': ac1,
                'ac2': ac2,
                'ac3': ac3,
                'slp': slp
            }])
            new_train.to_sql('traindetail', engine, if_exists='append', index=False)
            print("\nTrain details added successfully!")
        
    except ValueError:
        print("\nInvalid input! Please enter numeric values.")
    except Exception as e:
        print(f"\nError: {e}")

def view_trains():
    """Display all available trains using pandas"""
    print("\n" + "="*80)
    print("ALL TRAINS")
    print("="*80)
    
    engine = get_engine()
    if not engine:
        return
    
    # Read trains using pandas
    df_trains = pd.read_sql("SELECT * FROM traindetail", engine)
    
    if df_trains.empty:
        print("\nNo trains found.")
    else:
        # Format the display with better alignment
        print(f"\n{'Train Name':<25} {'Train No':<12} {'AC1':<8} {'AC2':<8} {'AC3':<8} {'Sleeper':<10}")
        print("-" * 80)
        for _, row in df_trains.iterrows():
            print(f"{row['tname']:<25} {row['tno']:<12} {row['ac1']:<8} {row['ac2']:<8} {row['ac3']:<8} {row['slp']:<10}")

def reserve_ticket():
    """Reserve a train ticket for passengers"""
    print("\n" + "="*60)
    print("TRAIN RESERVATION SYSTEM")
    print("="*60)
    
    try:
        pname = input("\nEnter passenger name: ")
        age = int(input("Enter age of passenger: "))
        gndr = input("Enter gender (M/F): ").upper()
        
        conn = get_connection()
        if not conn:
            return
        
        cursor = conn.cursor()
        cursor.execute("SELECT tno, tname FROM traindetail")
        trains = cursor.fetchall()
        
        if not trains:
            print("\nNo trains available!")
            cursor.close()
            conn.close()
            return
        
        print("\nAvailable Trains:")
        for train in trains:
            print(f"Train Number: {train[0]}, Train Name: {train[1]}")
        
        tno = int(input("\nEnter train number: "))
        
        cursor.execute("SELECT * FROM traindetail WHERE tno = %s", (tno,))
        train_data = cursor.fetchone()
        
        if not train_data:
            print("\nTrain not found!")
            cursor.close()
            conn.close()
            return
        
        noofpas = int(input("Enter number of passengers: "))
        
        print("\nSelect a class you would like to travel in:")
        print("1. AC FIRST CLASS")
        print("2. AC SECOND CLASS")
        print("3. AC THIRD CLASS")
        print("4. SLEEPER CLASS")
        
        cls_choice = input("\nEnter your choice: ")
        
        if cls_choice not in ['1', '2', '3', '4']:
            print("\nInvalid class choice!")
            cursor.close()
            conn.close()
            return
        
        # Check if enough seats are available
        available_seats = {'1': train_data[2], '2': train_data[3], '3': train_data[4], '4': train_data[5]}
        
        if available_seats[cls_choice] < noofpas:
            print(f"\nOnly {available_seats[cls_choice]} seats available!")
            cursor.close()
            conn.close()
            return
        
        # Define class names and ticket prices
        class_info = {
            '1': ('AC FIRST CLASS', 1600),
            '2': ('AC SECOND CLASS', 1000),
            '3': ('AC THIRD CLASS', 600),
            '4': ('SLEEPER CLASS', 400)
        }
        
        cls_name, price = class_info[cls_choice]
        amt = price * noofpas
        
        # Generate random PNR number
        pnr = random.randint(10000, 99999)
        
        # Insert reservation into database
        cursor.execute(
            "INSERT INTO reservationdetail (pnr, tno, pname, age, gndr, noofpas, cls, amt, status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (pnr, tno, pname, age, gndr, noofpas, cls_name, amt, 'confirmed')
        )
        
        # Insert passenger details
        cursor.execute(
            "INSERT INTO passengers (pname, age, gndr, tno, pnr, status) VALUES (%s, %s, %s, %s, %s, %s)",
            (pname, age, gndr, tno, pnr, 'confirmed')
        )
        
        # Update available seats
        class_columns = {'1': 'ac1', '2': 'ac2', '3': 'ac3', '4': 'slp'}
        column = class_columns[cls_choice]
        cursor.execute(f"UPDATE traindetail SET {column} = {column} - %s WHERE tno = %s", (noofpas, tno))
        
        conn.commit()
        
        print("\n" + "="*60)
        print("RESERVATION CONFIRMED!")
        print("="*60)
        print(f"PNR Number: {pnr}")
        print(f"Amount: Rs. {amt}")
        print(f"Status: confirmed")
        print("\nInsertion completed")
        
        cursor.close()
        conn.close()
        
    except ValueError:
        print("\nInvalid input!")
    except Exception as e:
        print(f"\nError: {e}")

def cancel_ticket():
    """Cancel an existing ticket reservation"""
    print("\n" + "="*60)
    print("TICKET CANCELLATION")
    print("="*60)
    
    try:
        pnr = int(input("\nEnter PNR for cancellation: "))
        
        conn = get_connection()
        if not conn:
            return
        
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reservationdetail WHERE pnr = %s", (pnr,))
        reservation = cursor.fetchone()
        
        if not reservation:
            print(f"\nPNR {pnr} not found!")
        elif reservation[8] == 'cancelled':
            print(f"\nTicket already cancelled!")
        else:
            tno = reservation[1]
            cls = reservation[6]
            noofpas = reservation[5]
            
            # Update reservation status to cancelled
            cursor.execute("UPDATE reservationdetail SET status = 'cancelled' WHERE pnr = %s", (pnr,))
            cursor.execute("UPDATE passengers SET status = 'cancelled' WHERE pnr = %s", (pnr,))
            
            # Return the seats back to available pool
            class_map = {
                'AC FIRST CLASS': 'ac1',
                'AC SECOND CLASS': 'ac2',
                'AC THIRD CLASS': 'ac3',
                'SLEEPER CLASS': 'slp'
            }
            
            column = class_map.get(cls)
            if column:
                cursor.execute(f"UPDATE traindetail SET {column} = {column} + %s WHERE tno = %s", (noofpas, tno))
            
            conn.commit()
            
            print("\n" + "="*60)
            print("CANCELLATION SUCCESSFUL!")
            print("="*60)
            print(f"PNR {pnr} has been cancelled.")
        
        cursor.close()
        conn.close()
        
    except ValueError:
        print("\nInvalid PNR!")
    except Exception as e:
        print(f"\nError: {e}")

def display_pnr_status():
    """Check and display PNR status using pandas"""
    print("\n" + "="*100)
    print("PNR STATUS")
    print("="*100)
    
    try:
        pnr = int(input("\nEnter PNR NUMBER: "))
        
        engine = get_engine()
        if not engine:
            return
        
        # Read PNR details using pandas
        df_pnr = pd.read_sql(f"SELECT * FROM reservationdetail WHERE pnr = {pnr}", engine)
        
        if df_pnr.empty:
            print(f"\nNo record found for PNR {pnr}")
        else:
            print("\n" + "-"*100)
            print("PNR STATUS DETAILS")
            print("-"*100)
            # Format the display with better alignment
            print(f"{'PNR':<8} {'Train No':<10} {'Name':<20} {'Age':<5} {'Gender':<8} {'Passengers':<12} {'Class':<18} {'Amount':<10} {'Status':<12}")
            print("-" * 100)
            for _, row in df_pnr.iterrows():
                print(f"{row['pnr']:<8} {row['tno']:<10} {row['pname']:<20} {row['age']:<5} {row['gndr']:<8} {row['noofpas']:<12} {row['cls']:<18} {row['amt']:<10} {row['status']:<12}")
        
    except ValueError:
        print("\nInvalid PNR!")
    except Exception as e:
        print(f"\nError: {e}")

def display_passengers():
    """Display all passenger records using pandas"""
    print("\n" + "="*90)
    print("PASSENGERS DETAIL")
    print("="*90)
    
    engine = get_engine()
    if not engine:
        return
    
    # Read passengers using pandas
    df_passengers = pd.read_sql("SELECT * FROM passengers", engine)
    
    if df_passengers.empty:
        print("\nNo passenger records found.")
    else:
        # Format the display with better alignment
        print(f"\n{'Name':<20} {'Age':<5} {'Gender':<8} {'Train No':<10} {'PNR':<10} {'Status':<12}")
        print("-" * 90)
        for _, row in df_passengers.iterrows():
            print(f"{row['pname']:<20} {row['age']:<5} {row['gndr']:<8} {row['tno']:<10} {row['pnr']:<10} {row['status']:<12}")

def main():
    """Main function to run the railway reservation system"""
    print("\n" + "*"*60)
    print("WELCOME TO RAILWAY RESERVATION SYSTEM")
    print("*"*60)
    
    print("\nInitializing database...")
    initialize_database()
    
    while True:
        print("\n" + "="*60)
        print("Railway Reservation System")
        print("="*60)
        print("1. Train Detail")
        print("2. Reservation of Ticket")
        print("3. Cancellation of Ticket")
        print("4. Display PNR status")
        print("5. Passengers Detail")
        print("6. Quit")
        print("="*60)
        
        choice = input("\nEnter your choice: ")
        
        if choice == '1':
            # Train management submenu
            while True:
                print("\n" + "-"*60)
                print("TRAIN DETAIL MENU")
                print("-"*60)
                print("1. Add Train")
                print("2. View All Trains")
                print("3. Back to Main Menu")
                
                sub_choice = input("\nEnter your choice: ")
                
                if sub_choice == '1':
                    add_train()
                elif sub_choice == '2':
                    view_trains()
                elif sub_choice == '3':
                    break
                else:
                    print("\nInvalid choice!")
        
        elif choice == '2':
            reserve_ticket()
        
        elif choice == '3':
            cancel_ticket()
        
        elif choice == '4':
            display_pnr_status()
        
        elif choice == '5':
            display_passengers()
        
        elif choice == '6':
            print("\n" + "="*60)
            print("Thank you for using Railway Reservation System!")
            print("="*60)
            break
        
        else:
            print("\nInvalid choice! Please enter a number between 1 and 6.")

if __name__ == "__main__":
    main()
