import sqlite3

def create_database():
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    
    # Drop tables if they exist
    cursor.execute('''DROP TABLE IF EXISTS orders''')
    cursor.execute('''DROP TABLE IF EXISTS tables''')
    cursor.execute('''DROP TABLE IF EXISTS mail_pass''')  # Drop mail_pass table if exists
    
    # Create orders table (including the new 'paid' column and customer_email column)
    cursor.execute('''CREATE TABLE orders (
                        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        customer_name TEXT,
                        customer_mobile TEXT,
                        customer_email TEXT,  -- Added customer_email column
                        staff_name TEXT,
                        total_amount REAL,
                        gst REAL,
                        discount REAL,
                        final_amount REAL,
                        table_number INTEGER,
                        items TEXT,
                        paid TEXT DEFAULT 'No'  -- Default value for paid column
                      )''')

    # Create tables table (including primary key and occupied status)
    cursor.execute('''CREATE TABLE tables (
                        table_number INTEGER PRIMARY KEY,
                        is_occupied BOOLEAN
                      )''')

    # Create mail_pass table
    cursor.execute('''CREATE TABLE mail_pass (
                        mail_pass TEXT
                      )''')

    # Insert initial table data (assuming 10 tables)
    for i in range(1, 11):
        cursor.execute("INSERT OR IGNORE INTO tables (table_number, is_occupied) VALUES (?, ?)", (i, False))

    # Insert mail_pass value into mail_pass table
    cursor.execute("INSERT INTO mail_pass (mail_pass) VALUES (?)", ('ujag buul rjyr xksd',))

    conn.commit()
    conn.close()

# Call the function to create the database and tables if they don't exist
create_database()
