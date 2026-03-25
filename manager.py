import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

tree = None
search_entry = None
search_criteria = None
search_status = None
search_button = None
table_number_dropdown = None

def fetch_bills(search_value=None, search_by=None, clear_search=False):
    global tree, search_entry, search_criteria, search_status, table_number_dropdown
    
    if tree is None:
        messagebox.showerror("Error", "Treeview is not initialized.")
        return
    
    if clear_search:
        search_entry.delete(0, tk.END)
        search_criteria.set("Customer Name")
        search_status.set("Yes")
        table_number_dropdown.set("1")

    for row in tree.get_children():
        tree.delete(row)
    
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    
    if search_value and search_by:
        if search_by in ["order_id", "table_number"]:
            query = f"SELECT order_id, customer_name, customer_mobile, customer_email, staff_name, final_amount, table_number, paid FROM orders WHERE {search_by} = ?"
            cursor.execute(query, (search_value,))
        else:
            query = f"SELECT order_id, customer_name, customer_mobile, customer_email, staff_name, final_amount, table_number, paid FROM orders WHERE {search_by} LIKE ?"
            cursor.execute(query, ('%' + search_value + '%',))
    elif search_by == "paid":
        query = "SELECT order_id, customer_name, customer_mobile, customer_email, staff_name, final_amount, table_number, paid FROM orders WHERE paid = ?"
        cursor.execute(query, (search_value,))
    else:
        cursor.execute("SELECT order_id, customer_name, customer_mobile, customer_email, staff_name, final_amount, table_number, paid FROM orders")
    
    rows = cursor.fetchall()
    for row in rows:
        tree.insert("", tk.END, values=row)
    conn.close()

def mark_as_paid():
    global tree
    
    if tree is None:
        messagebox.showerror("Error", "Treeview is not initialized.")
        return
    
    selected_item = tree.selection()
    if not selected_item:
        messagebox.showwarning("No Selection", "Please select an order to mark as paid.")
        return
    
    order_values = tree.item(selected_item[0])['values']
    order_id = order_values[0]
    table_number = order_values[-2]
    paid_status = order_values[-1]

    if paid_status == 'Yes':
        messagebox.showinfo("Already Paid", "This order has already been marked as paid.")
        return
    
    conn = sqlite3.connect('restaurant_billing.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET paid = 'Yes' WHERE order_id = ?", (order_id,))
    cursor.execute("UPDATE tables SET is_occupied = 0 WHERE table_number = ?", (table_number,))
    conn.commit()
    conn.close()
    
    fetch_bills()
    
    messagebox.showinfo("Success", f"The order has been marked as paid, and table {table_number} is now free.")

def search_orders():
    search_value = search_entry.get() if search_criteria.get() not in ["Paid Status", "Table Number"] else search_status.get() if search_criteria.get() == "Paid Status" else table_number_dropdown.get()
    search_by_map = {
        "Customer Name": "customer_name",
        "Staff Name": "staff_name",
        "Email ID": "customer_email",
        "Order ID": "order_id",
        "Table Number": "table_number",
        "Paid Status": "paid"
    }
    search_by = search_by_map.get(search_criteria.get(), "customer_name")
    fetch_bills(search_value, search_by)

def refresh_orders():
    fetch_bills(clear_search=True)

def on_search_criteria_change(event):
    global search_entry, search_status, search_button, table_number_dropdown
    if search_criteria.get() == "Paid Status":
        search_entry.pack_forget()
        search_button.pack(side=tk.RIGHT, padx=10)
        search_status.pack(side=tk.LEFT, padx=10)
        table_number_dropdown.pack_forget()
    elif search_criteria.get() == "Table Number":
        search_entry.pack_forget()
        search_button.pack(side=tk.RIGHT, padx=10)
        table_number_dropdown.pack(side=tk.LEFT, padx=10)
        search_status.pack_forget()
    else:
        search_status.pack_forget()
        search_entry.pack(side=tk.LEFT, padx=10)
        search_button.pack(side=tk.RIGHT, padx=10)
        table_number_dropdown.pack_forget()

def main():
    global tree, search_entry, search_criteria, search_status, search_button, table_number_dropdown
    root = tk.Tk()
    root.title("Manager's View of Bills")
    root.state('zoomed')

    search_frame = tk.Frame(root)
    search_frame.pack(pady=10)

    search_label = tk.Label(search_frame, text="Search by:")
    search_label.pack(side=tk.LEFT, padx=10)

    search_criteria = tk.StringVar(value="Customer Name")
    search_options = ttk.Combobox(search_frame, textvariable=search_criteria, values=["Customer Name", "Staff Name", "Email ID", "Order ID", "Table Number", "Paid Status"], state="readonly")
    search_options.pack(side=tk.LEFT, padx=10)
    search_options.bind("<<ComboboxSelected>>", on_search_criteria_change)

    search_entry = tk.Entry(search_frame, width=30)
    search_entry.pack(side=tk.LEFT, padx=10)

    search_status = ttk.Combobox(search_frame, values=["Yes", "No"], state="readonly")
    search_status.set("Yes")

    table_number_dropdown = ttk.Combobox(search_frame, values=[str(i) for i in range(1, 11)], state="readonly")
    table_number_dropdown.set("1")

    search_button = tk.Button(search_frame, text="Search", command=search_orders, width=15)
    search_button.pack(side=tk.RIGHT, padx=10)

    columns = ("Order ID", "Customer Name", "Customer Mobile", "Customer Email", "Staff Name", "Final Amount", "Table Number", "Paid")
    tree = ttk.Treeview(root, columns=columns, show="headings")
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=120, anchor="center")
    tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    fetch_bills()

    button_frame = tk.Frame(root)
    button_frame.pack(pady=10)

    refresh_button = tk.Button(button_frame, text="Refresh Orders", command=refresh_orders, width=15)
    refresh_button.pack(side=tk.LEFT, padx=10)

    mark_paid_button = tk.Button(button_frame, text="Mark as Paid", command=mark_as_paid, width=15)
    mark_paid_button.pack(side=tk.LEFT)

    style = ttk.Style()
    style.configure("Treeview", font=("Arial", 12), rowheight=25)
    style.configure("Treeview.Heading", font=("Arial", 12, "bold"))

    root.mainloop()

if __name__ == "__main__":
    main()
