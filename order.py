import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime
import re
from fpdf import FPDF
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Define menu items
menu_items = {
    'Starters': [
        ('Paneer Tikka', 180),
        ('Samosa', 120),
        ('Papdi Chaat', 90)
    ],
    'Main Course': [
        ('Butter Chicken', 300),
        ('Palak Paneer', 250),
        ('Biryani', 220)
    ],
    'Desserts': [
        ('Gulab Jamun', 80),
        ('Rasgulla', 100),
        ('Kulfi', 120)
    ]
}

def send_email(customer_email, bill_pdf_path):
    # Fetch email credentials from database
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    cursor.execute('SELECT mail_pass FROM mail_pass LIMIT 1')
    mail_password = cursor.fetchone()[0]
    conn.close()

    # Email details
    sender_email = 'binary.bites.restaurant@gmail.com'
    receiver_email = customer_email
    subject = 'Your Bill from Binary Bites Restaurant'

    # Create message container
    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = subject

    # Email body in HTML format
    body = """
    <html>
      <body>
        <p>Dear Customer,</p>
        <p>Please find your bill attached.</p>
        <p>Thank you for dining with us!</p>
      </body>
    </html>
    """
    msg.attach(MIMEText(body, 'html'))

    # Attach bill PDF
    with open(bill_pdf_path, 'rb') as attachment:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(attachment.read())
    encoders.encode_base64(part)
    part.add_header(
        'Content-Disposition',
        f'attachment; filename= {"BillGenie.pdf"}',
    )
    msg.attach(part)

    # Connect to Gmail SMTP server
    try:
        messagebox.showinfo("Sending Email", f"Sending the bill over Email to {receiver_email}...")
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(sender_email, mail_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
        messagebox.showinfo("Email Sent", f"The bill has been successfully sent to {receiver_email} !")
    except Exception as e:
        messagebox.showerror("Email Error", f"An error occurred while sending the email: {str(e)}")

def generate_pdf(bill_text):
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 12)
            self.cell(0, 10, 'BillGenie', 0, 1, 'C')

        def footer(self):
            self.set_y(-15)
            self.set_font('Arial', 'I', 8)
            self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    pdf = PDF()
    pdf.add_page()
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 10, bill_text)

    # Save PDF to Downloads folder
    filename = f"Bill_{order_id}.pdf"
    pdf_output_path = os.path.join(os.path.expanduser('~'), 'Downloads', filename)
    pdf.output(pdf_output_path)

    # Show messagebox that bill has been downloaded
    messagebox.showinfo("Bill Downloaded", f"The bill has been downloaded as '{filename}' to {pdf_output_path}.")
    return pdf_output_path

# Function to validate discount input
def validate_discount(input_value):
    if input_value == "":
        return True  # Allow empty input (text deletion)
    if input_value.isdigit():
        value = int(input_value)
        if 0 <= value <= 99:
            return True
    return False

def generate_bill():
    global selected_items, total_amount, discount_amount, final_amount, table_number, order_id

    # Retrieve input values
    customer_name = customer_name_entry.get().strip()
    customer_mobile = customer_mobile_entry.get().strip()
    customer_email = customer_email_entry.get().strip()
    staff_name = staff_name_entry.get().strip()
    discount = discount_entry.get().strip()
    promo_code = promo_code_entry.get().strip()

    # Validate customer name
    if not (customer_name.replace(" ", "").isalnum() or ' ' in customer_name) or len(customer_name) < 3:
        messagebox.showwarning("Input Error", "Customer name must contain only alphabets, spaces, and digits with minimum length of 3.")
        return

    # Validate staff name
    if not (staff_name.replace(" ", "").isalnum() or ' ' in staff_name) or len(staff_name) < 3:
        messagebox.showwarning("Input Error", "Staff name must contain only alphabets, spaces, and digits with minimum length of 3.")
        return

    # Validate mobile number format
    if not (customer_mobile.isdigit() and len(customer_mobile) == 10 and customer_mobile[0] in '6789'):
        messagebox.showwarning("Input Error", "Please enter a 10-digit mobile number starting with 6, 7, 8, or 9.")
        return

    # Validate email format
    if not re.match(r"[^@]+@[^@]+\.[^@]+", customer_email):
        messagebox.showwarning("Input Error", "Please enter a valid email address.")
        return

    # Validate discount input if not empty
    if discount:
        try:
            discount = int(discount)
            if not (0 <= discount <= 100):
                raise ValueError
        except ValueError:
            messagebox.showwarning("Input Error", "Discount must be an integer between 0 and 100.")
            return

    # Validate promo code
    promo_code = promo_code.strip().upper()  # Convert promo code to uppercase for case insensitivity
    if promo_code not in ["BINARYBITES10", "BINARYBITES5", "SCCE", ""]:
        messagebox.showwarning("Input Error", "Invalid promo code.")
        return
    else:
        if promo_code == "BINARYBITES5":
            promo_discount = 5
        elif promo_code == "BINARYBITES10":
            promo_discount = 10
        elif promo_code == "SCCE":
            promo_discount = 20
        else:
            promo_discount = 0

    # Calculate total amount
    selected_items = []
    total_amount = 0

    for category, items in menu_items.items():
        for item, price in items:
            quantity = item_vars[item].get()
            if quantity:
                try:
                    quantity = int(quantity)
                    if quantity < 0:
                        raise ValueError
                except ValueError:
                    messagebox.showwarning("Input Error", f"Quantity for {item} must be a non-negative integer.")
                    return
                if quantity > 0:
                    item_cost = price * quantity
                    total_amount += item_cost
                    selected_items.append(f"{item} x{quantity} @ Rs. {price} each = Rs. {item_cost}")

    if not selected_items:
        messagebox.showwarning("Input Error", "No items selected.")
        return

    # Calculate discount amount
    if discount:
        discount_amount = (total_amount * discount) / 100
    else:
        discount_amount = 0

    # Calculate discounted amount after initial discount
    discounted_amount = total_amount - discount_amount

    # Apply promo code discount
    promo_discount_amount = (discounted_amount * promo_discount) / 100
    final_amount = discounted_amount - promo_discount_amount

    # Assign table number
    table_number = assign_table()
    if table_number is None:
        messagebox.showerror("No Tables Available", "No free tables are available. Please wait until a table is free.")
        return

    # Insert order into database
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    cursor.execute('''INSERT INTO orders (customer_name, customer_mobile, customer_email, staff_name, total_amount, discount, final_amount, table_number, items, paid) 
                      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                   (customer_name, customer_mobile, customer_email, staff_name, total_amount, discount, final_amount, table_number, ', '.join(selected_items), 'No'))
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    # Generate bill text for display
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bill_text = f"Binary Bites\n\nTimestamp: {timestamp}\nOrder ID: {order_id}\nTable Number: {table_number}\nCustomer Name: {customer_name}\nCustomer Mobile: {customer_mobile}\nCustomer Email: {customer_email}\nStaff Name: {staff_name}\n\nItems:\n"
    
    for item in selected_items:
        bill_text += f"{item}\n"
    
    bill_text += f"\nTotal Amount: Rs. {total_amount}\nDiscount: Rs. {discount_amount} ({discount}%)\nPromo Code Discount: {promo_discount}% (Rs. {promo_discount_amount})\n\nFinal Amount: Rs. {final_amount}"

    # Display bill text in bill textbox
    bill_textbox.config(state=tk.NORMAL)
    bill_textbox.delete(1.0, tk.END)
    bill_textbox.insert(tk.END, bill_text)
    bill_textbox.config(state=tk.DISABLED)

    # Generate PDF and save to Downloads folder
    pdf_path = generate_pdf(bill_text)
    send_email(customer_email, pdf_path)

    # Switch to bill view
    show_bill_view()





# Function to assign a free table number
def assign_table():
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    cursor.execute('''SELECT table_number FROM tables WHERE is_occupied = 0 LIMIT 1''')
    table = cursor.fetchone()
    if table:
        table_number = table[0]
        cursor.execute('''UPDATE tables SET is_occupied = 1 WHERE table_number = ?''', (table_number,))
        conn.commit()
        conn.close()
        return table_number
    conn.close()
    return None

# Function to switch to bill display view
def show_bill_view():
    # Hide current frames
    customer_frame.pack_forget()
    menu_frame.pack_forget()
    discount_frame.pack_forget()
    button_frame.pack_forget()  # Also hide the button frame

    # Show bill display frame and button frame
    bill_display_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
    take_new_order_button.pack(side=tk.BOTTOM, padx=10)

def take_new_order():
    # Reset input fields
    customer_name_entry.delete(0, tk.END)
    customer_mobile_entry.delete(0, tk.END)
    customer_email_entry.delete(0, tk.END)
    staff_name_entry.delete(0, tk.END)
    discount_entry.delete(0, tk.END)  # Clear discount entry

    # Reset validation for discount entry
    discount_entry.configure(validate='none')  # Temporarily disable validation
    discount_entry.delete(0, tk.END)  # Clear the entry
    discount_entry.configure(validate='key', validatecommand=validate_discount_cmd)  # Restore validation

    promo_code_entry.delete(0, tk.END)

    for var in item_vars.values():
        var.set("")

    # Reset bill display
    bill_textbox.config(state=tk.NORMAL)
    bill_textbox.delete(1.0, tk.END)
    bill_textbox.config(state=tk.DISABLED)

    # Hide bill display frame
    bill_display_frame.pack_forget()

    # Show customer, menu, discount frames
    customer_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
    menu_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
    discount_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)

    # Pack the button frame and the generate bill button
    button_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
    generate_bill_button.pack(side=tk.LEFT, padx=10)


# Create the main application window
app = tk.Tk()
app.title("BillGenie")
app.state('zoomed')

# Define the font size and padding
font_size = 12
padding = 10

# Define the colors
bg_color = "#f0f0f0"  # Light gray background
section_bg_color = "#d3d3d3"  # Light gray for sections
button_bg_color = "#4CAF50"  # Green for buttons
button_fg_color = "#ffffff"  # White text for buttons
text_color = "#333333"  # Dark gray text color

# Set the background color of the main window
app.configure(bg=bg_color)

# Update background colors of frames
customer_frame = tk.Frame(app, bg=section_bg_color, padx=padding, pady=padding)
menu_frame = tk.Frame(app, bg=section_bg_color, padx=padding, pady=padding)
discount_frame = tk.Frame(app, bg=section_bg_color, padx=padding, pady=padding)
bill_display_frame = tk.Frame(app, bg=section_bg_color, padx=padding, pady=padding)
button_frame = tk.Frame(app, bg=section_bg_color, padx=padding, pady=padding)

# Update label and entry colors
label_bg_color = section_bg_color
label_fg_color = text_color
entry_bg_color = "#ffffff"  # White for entry background

# Add widgets to the customer_frame
tk.Label(customer_frame, text="Customer Details", font=("Helvetica", font_size, "bold"), bg=section_bg_color).grid(row=0, column=0, columnspan=2, pady=(0, padding))

tk.Label(customer_frame, text="Customer Name:", font=("Helvetica", font_size), bg=section_bg_color).grid(row=1, column=0, sticky="e", pady=(0, padding))
customer_name_entry = ttk.Entry(customer_frame, font=("Helvetica", font_size))
customer_name_entry.grid(row=1, column=1, pady=(0, padding))

tk.Label(customer_frame, text="Customer Mobile:", font=("Helvetica", font_size), bg=section_bg_color).grid(row=2, column=0, sticky="e", pady=(0, padding))
customer_mobile_entry = ttk.Entry(customer_frame, font=("Helvetica", font_size))
customer_mobile_entry.grid(row=2, column=1, pady=(0, padding))

tk.Label(customer_frame, text="Customer Email:", font=("Helvetica", font_size), bg=section_bg_color).grid(row=3, column=0, sticky="e", pady=(0, padding))
customer_email_entry = ttk.Entry(customer_frame, font=("Helvetica", font_size))
customer_email_entry.grid(row=3, column=1, pady=(0, padding))

tk.Label(customer_frame, text="Staff Name:", font=("Helvetica", font_size), bg=section_bg_color).grid(row=4, column=0, sticky="e", pady=(0, padding))
staff_name_entry = ttk.Entry(customer_frame, font=("Helvetica", font_size))
staff_name_entry.grid(row=4, column=1, pady=(0, padding))
# Add widgets to the menu_frame
tk.Label(menu_frame, text="Select Items", font=("Helvetica", font_size, "bold"), bg=section_bg_color).grid(row=0, column=0, columnspan=3, pady=(0, padding))

item_vars = {}
row = 1

for category, items in menu_items.items():
    tk.Label(menu_frame, text=category, font=("Helvetica", font_size, "bold"), bg=section_bg_color).grid(row=row, column=0, pady=(padding, 0))
    col = 1
    for item, price in items:
        var = tk.StringVar(value="")
        item_vars[item] = var
        tk.Label(menu_frame, text=f"{item} (Rs. {price})", font=("Helvetica", font_size), bg=section_bg_color).grid(row=row, column=col, sticky="w", padx=(0, padding))
        tk.Entry(menu_frame, textvariable=var, width=5, font=("Helvetica", font_size)).grid(row=row, column=col+1, padx=(0, padding))
        col += 2
    row += 1

# Pack the customer_frame, menu_frame, and discount_frame initially
customer_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
menu_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)
discount_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)

# Add widgets to the discount_frame
tk.Label(discount_frame, text="Discount and Promo Code", font=("Helvetica", font_size, "bold"), bg=section_bg_color).grid(row=0, column=0, columnspan=2, pady=(0, padding))

validate_discount_cmd = (app.register(validate_discount), '%P', '%d')

tk.Label(discount_frame, text="Discount (%):", font=("Helvetica", font_size), bg=section_bg_color).grid(row=1, column=0, sticky="e", pady=(0, padding))
discount_entry = ttk.Entry(discount_frame, validate='key', validatecommand=validate_discount_cmd, font=("Helvetica", font_size))
discount_entry.grid(row=1, column=1, pady=(0, padding))

tk.Label(discount_frame, text="Promo Code:", font=("Helvetica", font_size), bg=section_bg_color).grid(row=2, column=0, sticky="e", pady=(0, padding))
promo_code_entry = ttk.Entry(discount_frame, font=("Helvetica", font_size))
promo_code_entry.grid(row=2, column=1, pady=(0, padding))

# Add Generate Bill button
generate_bill_button = tk.Button(button_frame, text="Generate Bill", font=("Helvetica", font_size), bg=button_bg_color, fg=button_fg_color, command=generate_bill)
generate_bill_button.pack(side=tk.LEFT, padx=10)

# Pack the button_frame below the discount_frame
button_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=padding, pady=padding)

# Add widgets to the bill_display_frame
bill_textbox = tk.Text(bill_display_frame, font=("Helvetica", font_size), wrap=tk.WORD, bg=section_bg_color)
bill_textbox.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

# Add Take New Order button in bill display frame
take_new_order_button = tk.Button(bill_display_frame, text="Take a New Order", font=("Helvetica", font_size), bg=button_bg_color, fg=button_fg_color, command=take_new_order)
take_new_order_button.pack(side=tk.BOTTOM, padx=10)

# Start the tkinter main loop
app.mainloop()
