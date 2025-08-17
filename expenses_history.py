import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font
import sqlite3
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

class ExpensesHistory(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the user interface"""
        self.configure(fg_color="#F5F5F5")
        
        # Define styling variables
        self.FONT = ("Segoe UI", 14)
        self.LABEL_FONT = ("Segoe UI", 17, "bold")
        self.ENTRY_FONT = ("Segoe UI", 13)
        self.ENTRY_WIDTH = 300  # pixels

        # --- Header Frame ---
        header_frame = ctk.CTkFrame(self, fg_color="#1B1B22", height=140, corner_radius=0)
        header_frame.pack(fill="x", pady=0)
        header_frame.pack_propagate(False)

        # Navigation frame for buttons
        nav_frame = ctk.CTkFrame(header_frame, fg_color="#1B1B22", corner_radius=0)
        nav_frame.pack(fill="x", pady=10)

        # Back button (left)
        back_btn = ctk.CTkButton(
            nav_frame, 
            text="← Back", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=25, 
            font=("Segoe UI", 14, "bold"), 
            width=120, 
            height=45,
            text_color="white",
            command=self.show_expense_recording
        )
        back_btn.pack(side="left", padx=30)

        # Main heading
        main_heading = ctk.CTkLabel(
            header_frame, 
            text="Expenses History", 
            font=("Arial", 49, "bold"), 
            text_color="white"
        )
        main_heading.pack(pady=(0, 0))

        # --- Treeview for History ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("expense_id", "category", "expense", "description", "amount", "expense_date")
        style = ttk.Style()
        style.theme_use('clam')  # Use 'clam' theme to ensure background color support
        style.configure("Treeview", font=self.FONT, rowheight=30)
        style.configure("Treeview.Heading", font=(self.FONT[0], self.FONT[1], "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("expense_id", text="ID")
        self.tree.heading("category", text="Category")
        self.tree.heading("expense", text="Expense")
        self.tree.heading("description", text="Description")
        self.tree.heading("amount", text="Amount (UGX)")
        self.tree.heading("expense_date", text="Date")

        # Set individual column widths (in pixels)
        self.tree.column("expense_id", width=50, minwidth=50, stretch=False)  
        self.tree.column("category", width=100, minwidth=80, stretch=True)   
        self.tree.column("expense", width=200, minwidth=100, stretch=True)   
        self.tree.column("description", width=120, minwidth=150, stretch=True)  
        self.tree.column("amount", width=150, stretch=False)    
        self.tree.column("expense_date", width=120, minwidth=80, stretch=False)  

        # Add vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Load initial data
        self.refresh_tree()

    # Navigation methods
    def go_back(self):
        """Navigate back to dashboard"""
        self.controller.show_frame("JothaMetricsDashboard")

    def show_expense_recording(self):
        """Navigate to expense recording module"""
        self.controller.show_frame("ExpenseRecording")

    # Helper methods
    def fetch_expenses(self):
        """Fetch all expenses from database for Treeview display."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT e.expense_id, ec.category_name, e.predefined_expense, e.description, e.amount, e.expense_date
                FROM expenses e
                JOIN expense_categories ec ON e.expense_category_id = ec.expense_category_id
                ORDER BY e.expense_date DESC, e.expense_id DESC
            """)
            rows = cursor.fetchall()
            return rows
        except sqlite3.Error as e:
            print(f"Database Error (fetch_expenses): {e}")
            return []
        finally:
            conn.close()

    def refresh_tree(self):
        """Refresh the treeview with latest expense data"""
        # Clear existing data
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        # Fetch and populate new data
        expenses = self.fetch_expenses()
        for row in expenses:
            # Format amount with commas for display
            try:
                formatted_amount = locale.format_string("%.2f", row[4], grouping=True)
            except (ValueError, TypeError):
                formatted_amount = str(row[4])  # Fallback if formatting fails
            
            # Handle None values in description
            description = row[3] if row[3] is not None else ""
            
            # Create a new tuple with formatted amount
            formatted_row = (row[0], row[1], row[2], description, formatted_amount, row[5])
            self.tree.insert("", "end", values=formatted_row)

    def refresh_data(self):
        """Refresh data when frame is shown"""
        self.refresh_tree()

    def get_total_expenses(self):
        """Calculate and return total expenses"""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT SUM(amount) FROM expenses")
            result = cursor.fetchone()
            return result[0] if result[0] is not None else 0.0
        except sqlite3.Error as e:
            print(f"Database Error (get_total_expenses): {e}")
            return 0.0
        finally:
            conn.close()

    def get_expenses_by_category(self):
        """Get expenses grouped by category"""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT ec.category_name, SUM(e.amount) as total_amount, COUNT(e.expense_id) as expense_count
                FROM expenses e
                JOIN expense_categories ec ON e.expense_category_id = ec.expense_category_id
                GROUP BY ec.category_name
                ORDER BY total_amount DESC
            """)
            rows = cursor.fetchall()
            return rows
        except sqlite3.Error as e:
            print(f"Database Error (get_expenses_by_category): {e}")
            return []
        finally:
            conn.close()

    def get_expenses_by_date_range(self, start_date, end_date):
        """Get expenses within a specific date range"""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT e.expense_id, ec.category_name, e.predefined_expense, e.description, e.amount, e.expense_date
                FROM expenses e
                JOIN expense_categories ec ON e.expense_category_id = ec.expense_category_id
                WHERE e.expense_date BETWEEN ? AND ?
                ORDER BY e.expense_date DESC, e.expense_id DESC
            """, (start_date, end_date))
            rows = cursor.fetchall()
            return rows
        except sqlite3.Error as e:
            print(f"Database Error (get_expenses_by_date_range): {e}")
            return []
        finally:
            conn.close()