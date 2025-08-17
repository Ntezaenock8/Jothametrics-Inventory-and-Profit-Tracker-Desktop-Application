import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font, messagebox
import sqlite3
from datetime import datetime
import locale

# Set locale for currency formatting
locale.setlocale(locale.LC_ALL, '')

DB_NAME = "database.db"

# --- Static Category-to-Expense Mapping ---
CATEGORY_EXPENSE_MAP = {
    "Staff & Employee Costs": [
        "Salaries & Wages",
        "NSSF Contributions (Employer portion)",
        "Staff Welfare (e.g., lunch allowance)",
        "Casual Labor Payments (e.g., offloading trucks)",
        "Staff Training & Development",
        "Medical Allowances / Insurance"
    ],
    "Store & Operational Costs": [
        "Shop/Store Rent",
        "Security Services (Askari)",
        "Bank Transaction Fees",
        "Stationery & Office Supplies",
        "Packaging Materials (e.g., boxes, bags)",
        "Cleaning Supplies & Services"
    ],
    "Utilities": [
        "Electricity",
        "Water (NWSC)",
        "Internet Subscription",
        "Airtime & Mobile Data Bundles",
        "Waste Disposal/Garbage Collection Fees"
    ],
    "Taxes & Licensing": [
        "Trading License (KCCA or Local Council)",
        "URA - VAT Payments",
        "URA - Income Tax/Presumptive Tax",
        "Property Rates",
        "Company Registration & Renewal Fees"
    ],
    "Transport & Logistics": [
        "Fuel for Delivery Vehicle/Motorcycle",
        "Boda Boda Delivery Fees",
        "Vehicle Maintenance & Repairs",
        "Vehicle Insurance & Licensing",
        "Parking Fees"
    ],
    "Maintenance & Repairs": [
        "Store Repairs & Maintenance",
        "Equipment Repairs",
        "Generator Fuel & Maintenance",
        "IT Support & Software Costs"
    ],
    "Marketing & Sales": [
        "Advertising",
        "Signage & Branding",
        "Social Media Promotion",
        "Customer Refreshments"
    ],
    "Professional Fees": [
        "Accounting & Bookkeeping Fees",
        "Legal & Consultation Fees",
        "Insurance Premiums"
    ],
    "Other": [
        "Donations & Sponsorships",
        "Bank Loan Interest",
        "Losses due to Damage or Theft",
        "Miscellaneous Supplies"
    ]
}

class ExpenseRecording(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        # Initialize variables
        self.expense_id_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.expense_var = tk.StringVar()
        self.description_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.expense_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        
        # Session data
        self.session_expenses = []
        
        # State tracking
        self.has_unsaved_changes = False
        
        self.setup_ui()
        self.setup_change_tracking()
        self.refresh_tree()
    
    def setup_ui(self):
        """Setup the user interface"""
        self.configure(fg_color="#F5F5F5")
        
        # --- Header Frame ---
        header_frame = ctk.CTkFrame(self, fg_color="#1B1B22", height=45, corner_radius=0)
        header_frame.pack(fill="x", pady=0)
        header_frame.pack_propagate(False)

        # Back button (left)
        back_btn = ctk.CTkButton(
            header_frame, 
            text="← Back", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=8, 
            font=("Segoe UI", 12, "bold"), 
            width=100, 
            height=30,
            text_color="white",
            command=self.go_back
        )
        back_btn.pack(side="left", padx=10)

        # Main heading (centered)
        main_heading = ctk.CTkLabel(
            header_frame, 
            text="Operating Costs Recording Module", 
            font=("Arial", 20, "bold"), 
            text_color="white"
        )
        main_heading.pack(side="left", expand=True)

        # Expenses History button
        history_btn = ctk.CTkButton(
            header_frame, 
            text="Expenses History", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=8, 
            font=("Segoe UI", 12, "bold"), 
            width=120, 
            height=30,
            text_color="white",
            command=self.show_expenses_history
        )
        history_btn.pack(side="left", padx=10)

        # Define fonts
        self.custom_font = font.Font(family="TkDefaultFont", size=13)
        self.combo_font = font.Font(family="TkDefaultFont", size=12)

        # --- Form Frame ---
        form = tk.Frame(self)
        form.pack(pady=10)

        # Category Combobox
        tk.Label(form, text="Category", font=self.custom_font).grid(row=0, column=0, sticky="e", padx=5, pady=5)
        self.category_combo = ttk.Combobox(form, textvariable=self.category_var, font=self.combo_font, width=50)
        self.category_combo.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        self.category_combo['values'] = list(CATEGORY_EXPENSE_MAP.keys())

        # Expense Combobox
        tk.Label(form, text="Expense", font=self.custom_font).grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.expense_combo = ttk.Combobox(form, textvariable=self.expense_var, font=self.combo_font, width=50)
        self.expense_combo.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        self.expense_combo['values'] = []

        # Description Entry
        tk.Label(form, text="Description", font=self.custom_font).grid(row=2, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.description_var, font=self.custom_font, width=50).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        # Amount
        tk.Label(form, text="Amount (UGX)", font=self.custom_font).grid(row=3, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.amount_var, font=self.custom_font, width=20).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        # Expense Date
        tk.Label(form, text="Expense Date (YYYY-MM-DD)", font=self.custom_font).grid(row=4, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.expense_date_var, font=self.custom_font, width=20).grid(row=4, column=1, sticky="w", padx=5, pady=5)
        tk.Label(form, text="e.g., 2025-08-05", font=self.custom_font, fg="gray50").grid(row=4, column=2, sticky="w", padx=5, pady=5)

        # --- Save Button Frame ---
        save_btn_frame = tk.Frame(self)
        save_btn_frame.pack(pady=5)
        tk.Button(save_btn_frame, text="Save Expense", font=self.custom_font, command=self.save_data, bg="#28a745", fg="white", width=15).pack()

        # --- Treeview for Preview ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("expense_id", "category", "expense", "description", "amount", "expense_date")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=self.custom_font)
        style.configure("Treeview.Heading", font=(self.custom_font.cget("family"), self.custom_font.cget("size"), "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("expense_id", text="ID")
        self.tree.heading("category", text="Category")
        self.tree.heading("expense", text="Expense")
        self.tree.heading("description", text="Description")
        self.tree.heading("amount", text="Amount (UGX)")
        self.tree.heading("expense_date", text="Expense Date")
        self.tree.column("expense_id", width=80, anchor="center")
        self.tree.column("category", width=150, anchor="w")
        self.tree.column("expense", width=200, anchor="w")
        self.tree.column("description", width=200, anchor="w")
        self.tree.column("amount", width=120, anchor="center")
        self.tree.column("expense_date", width=120, anchor="center")

        # Add vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # --- Edit/Delete Button Frame ---
        edit_delete_btn_frame = tk.Frame(self)
        edit_delete_btn_frame.pack(pady=5)
        ctk.CTkButton(
            edit_delete_btn_frame, 
            text="Edit", 
            font=("Segoe UI", 14, "bold"), 
            command=self.edit_selected, 
            fg_color="#00004d", 
            hover_color="#093b71", 
            width=120, 
            height=40, 
            text_color="white"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            edit_delete_btn_frame, 
            text="Delete", 
            font=("Segoe UI", 14, "bold"), 
            command=self.delete_selected, 
            fg_color="#8b0000", 
            hover_color="#D50816", 
            width=120, 
            height=40, 
            text_color="white"
        ).pack(side="left", padx=5)

        # Bind category change event
        self.category_var.trace_add("write", self.update_expense_options)

    def setup_change_tracking(self):
        """Setup change tracking for form fields"""
        self.category_var.trace_add("write", self.mark_changes)
        self.expense_var.trace_add("write", self.mark_changes)
        self.description_var.trace_add("write", self.mark_changes)
        self.amount_var.trace_add("write", self.mark_changes)
        self.expense_date_var.trace_add("write", self.mark_changes)

    def mark_changes(self, *args):
        """Mark that changes have been made"""
        if (self.category_var.get() or self.expense_var.get() or 
            self.description_var.get() or self.amount_var.get() or 
            self.expense_date_var.get()):
            self.has_unsaved_changes = True


    # Navigation methods
    def go_back(self):
        """Navigate back to dashboard, prompt to save if unsaved changes, and clear session/preview."""
        if self.has_unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before going back?"):
                self.save_data()
        # Always clear form and session data when going back
        self.clear_form()
        self.session_expenses = []
        self.refresh_tree()  # Clear the preview table
        self.has_unsaved_changes = False
        self.controller.show_frame("JothaMetricsDashboard")

    def show_expenses_history(self):
        """Navigate to expenses history view"""
        self.controller.show_frame("ExpensesHistory")

    # Helper methods
    def update_expense_options(self, *args):
        """Update Expense Combobox based on selected category."""
        category = self.category_var.get().strip()
        self.expense_combo['values'] = CATEGORY_EXPENSE_MAP.get(category, [])
        self.expense_var.set("")

    def save_expense(self, expense_id, category_name, predefined_expense, description, amount, expense_date):
        """Save or update expense data in expenses table."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")
            # Get or insert category_id
            cursor.execute("SELECT expense_category_id FROM expense_categories WHERE category_name = ?", (category_name,))
            category_id = cursor.fetchone()
            if not category_id:
                cursor.execute("INSERT INTO expense_categories (category_name) VALUES (?)", (category_name,))
                category_id = cursor.lastrowid
            else:
                category_id = category_id[0]
            
            if expense_id:  # Update existing expense
                cursor.execute("""
                    UPDATE expenses
                    SET expense_category_id = ?, predefined_expense = ?, description = ?, amount = ?, expense_date = ?
                    WHERE expense_id = ?
                """, (category_id, predefined_expense or None, description or None, amount, expense_date, expense_id))
            else:  # Insert new expense
                cursor.execute("""
                    INSERT INTO expenses (expense_category_id, predefined_expense, description, amount, expense_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (category_id, predefined_expense or None, description or None, amount, expense_date))
                expense_id = cursor.lastrowid
            
            conn.commit()
            return expense_id
        except sqlite3.OperationalError as e:
            conn.rollback()
            print(f"Database Error (save_expense): {e}")
            messagebox.showerror("Database Error", f"Error saving expense: {e}")
            return None
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Database Error (save_expense): {e}")
            messagebox.showerror("Database Error", f"Error saving expense: {e}")
            return None
        finally:
            conn.close()

    def delete_expense(self, expense_id):
        """Delete an expense from the database."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")
            cursor.execute("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
            conn.commit()
            return True
        except sqlite3.OperationalError as e:
            conn.rollback()
            print(f"Database Error (delete_expense): {e}")
            messagebox.showerror("Database Error", f"Error deleting expense: {e}")
            return False
        except sqlite3.Error as e:
            conn.rollback()
            print(f"Database Error (delete_expense): {e}")
            messagebox.showerror("Database Error", f"Error deleting expense: {e}")
            return False
        finally:
            conn.close()

    def edit_selected(self):
        """Edit selected expense from treeview"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an expense to edit.")
            return
        
        values = self.tree.item(selected[0])['values']
        self.expense_id_var.set(values[0])    # expense_id
        self.category_var.set(values[1])      # category_name
        self.update_expense_options()         # Update expense Combobox
        self.expense_var.set(values[2])       # predefined_expense
        self.description_var.set(values[3])   # description
        self.amount_var.set(str(values[4]).replace(',', ''))  # amount, remove commas for editing
        self.expense_date_var.set(values[5])  # expense_date
        self.has_unsaved_changes = False

    def delete_selected(self):
        """Delete selected expense"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an expense to delete.")
            return
        
        # Get the selected item and its values
        selected_item = selected[0]
        values = self.tree.item(selected_item)['values']
        
        # Query database to find the exact record
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        try:
            # Remove commas from amount for database comparison
            amount_for_db = float(str(values[4]).replace(',', ''))
            
            cursor.execute("""
                SELECT e.expense_id
                FROM expenses e
                JOIN expense_categories ec ON e.expense_category_id = ec.expense_category_id
                WHERE ec.category_name = ? 
                AND e.predefined_expense = ?
                AND (e.description = ? OR (e.description IS NULL AND ? = ''))
                AND e.amount = ?
                AND e.expense_date = ?
            """, (values[1], values[2], values[3], values[3], amount_for_db, values[5]))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                expense_id = result[0]
                
                # Show confirmation dialog
                if messagebox.askyesno("Confirm Deletion", 
                                      f"Are you sure you want to delete this expense?\n\n"
                                      f"Category: {values[1]}\n"
                                      f"Expense: {values[2]}\n"
                                      f"Amount: {values[4]}"):
                    
                    # Delete from database
                    if self.delete_expense(expense_id):
                        # Remove from session_expenses (ensure type match)
                        self.session_expenses = [exp for exp in self.session_expenses if exp[0] != int(expense_id)]
                        
                        # Remove directly from tree
                        self.tree.delete(selected_item)
                        
                        # Clear form and reset flags
                        self.clear_form()
                        self.has_unsaved_changes = False
                        messagebox.showinfo("Success", "Expense deleted successfully.")
                    else:
                        messagebox.showerror("Error", "Failed to delete expense from database.")
            else:
                messagebox.showerror("Error", "Could not find the selected expense in database.")
                
        except sqlite3.Error as e:
            conn.close()
            messagebox.showerror("Database Error", f"Error finding expense: {e}")
        except ValueError as e:
            conn.close()
            messagebox.showerror("Data Error", f"Invalid amount format: {e}")

    def save_data(self):
        """Save expense data"""
        # Validate inputs
        category_name = self.category_var.get().strip()
        if not category_name:
            messagebox.showerror("Missing Data", "Please select or enter a category.")
            return
        
        predefined_expense = self.expense_var.get().strip()
        if not predefined_expense:
            messagebox.showerror("Missing Data", "Please select or enter an expense.")
            return
        
        description = self.description_var.get().strip()
        # Allow empty description (nullable in database)
        
        amount = self.amount_var.get().strip().replace(',', '')
        try:
            amount = float(amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Amount", "Amount must be a positive number.")
            return
        
        expense_date = self.expense_date_var.get().strip()
        try:
            datetime.strptime(expense_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Expense date must be in YYYY-MM-DD format (e.g., 2025-08-05).")
            return
        
        # Save or update expense in database
        expense_id = self.expense_id_var.get()
        new_expense_id = self.save_expense(expense_id, category_name, predefined_expense, description, amount, expense_date)
        if new_expense_id:
            if expense_id:  # Update existing in session_expenses
                self.session_expenses = [exp for exp in self.session_expenses if exp[0] != int(expense_id)]
            # Append to session_expenses
            self.session_expenses.append((new_expense_id, category_name, predefined_expense, description, amount, expense_date))
            self.refresh_tree()
            self.clear_form()
            self.has_unsaved_changes = False

    def clear_form(self):
        """Clear all form fields"""
        self.expense_id_var.set("")
        self.category_var.set("")
        self.expense_var.set("")
        self.description_var.set("")
        self.amount_var.set("")
        self.expense_date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.category_combo['values'] = list(CATEGORY_EXPENSE_MAP.keys())
        self.expense_combo['values'] = []
        self.has_unsaved_changes = False

    def refresh_tree(self):
        """Refresh the treeview with session expenses"""
        for row in self.tree.get_children():
            self.tree.delete(row)
        for row in self.session_expenses:
            # Format amount with commas for display
            formatted_amount = locale.format_string("%.2f", row[4], grouping=True)
            self.tree.insert("", "end", values=(row[0], row[1], row[2], row[3], formatted_amount, row[5]))

    def refresh_data(self):
        """Refresh data when frame is shown"""
        # This method is called by the controller when showing this frame
        pass

    def on_closing(self):
        """Handle frame closing"""
        if self.has_unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before exiting?"):
                self.save_data()
        self.session_expenses = []  # Clear session data