import customtkinter as ctk
from tkinter import ttk, font, messagebox
import locale  
import tkinter as tk
# --- Helper Functions (modified to accept conn) ---
def get_inventory_batches(conn):
    """Fetch inventory batches for Treeview."""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ib.batch_id, p.product_name, b.brand_name, d.description_text,
               ib.quantity, ib.buying_price, ib.purchase_date, u.unit_name
        FROM inventory_batches ib
        JOIN products p ON ib.product_id = p.product_id
        JOIN brands b ON p.brand_id = b.brand_id
        JOIN descriptions d ON p.description_id = d.description_id
        JOIN units_of_measurement u ON ib.unit_id = u.unit_id
        ORDER BY ib.created_at DESC
    """)
    rows = cursor.fetchall()
    return [(f"{row[1]} - {row[2]} - {row[3]}", row[4], row[5], row[6], row[7]) for row in rows]

class RestockingHistoryView(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn

        self.setup_ui()

    def setup_ui(self):
        # Define styling variables
        FONT = ("Segoe UI", 14)
        LABEL_FONT = ("Segoe UI", 17, "bold")
        ENTRY_FONT = ("Segoe UI", 13)
        ENTRY_WIDTH = 300  # pixels

        # --- Header Frame ---
        header_frame = ctk.CTkFrame(self, fg_color="#1B1B22", height=140, corner_radius=0)
        header_frame.pack(fill="x", pady=0)
        header_frame.pack_propagate(False)

        # Navigation frame for buttons
        nav_frame = ctk.CTkFrame(header_frame, fg_color="#1B1B22", corner_radius=0)
        nav_frame.pack(fill="x", pady=10)

        # Back button (left)
        back_btn = ctk.CTkButton(nav_frame, text="← Back", fg_color="#15125D", hover_color="#1E1A7A",
                                 corner_radius=25, font=("Segoe UI", 14, "bold"), width=120, height=45,
                                 text_color="white", command=lambda: self.controller.show_frame("RestockingModule"))
        back_btn.pack(side="left", padx=30)

        # Main heading
        main_heading = ctk.CTkLabel(header_frame, text="Restocking History", 
                                    font=("Arial", 49, "bold"), text_color="white")
        main_heading.pack(pady=(0, 0))

        # --- Treeview for Inventory Batches ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("product", "quantity", "buying_price", "purchase_date", "unit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=FONT, rowheight=30)
        style.configure("Treeview.Heading", font=(FONT[0], FONT[1], "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("quantity", text="Quantity")
        self.tree.heading("buying_price", text="Buying Price")
        self.tree.heading("purchase_date", text="Purchase Date")
        self.tree.heading("unit", text="Unit of Measurement")
        self.tree.column("product", width=350, anchor="w")
        self.tree.column("quantity", width=80, anchor="center")
        self.tree.column("buying_price", width=120, anchor="center")
        self.tree.column("purchase_date", width=120, anchor="center")
        self.tree.column("unit", width=80, anchor="center")

        # Add vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # --- Message Label for No Records ---
        self.no_records_label = tk.Label(tree_frame, text="No restocking batch records found.", font=FONT, fg="red")
        self.no_records_label.grid(row=1, column=0, sticky="nsew", pady=10)
        self.no_records_label.grid_remove()  # Hide by default

        # --- Refresh Button ---
        refresh_btn_frame = tk.Frame(self)
        refresh_btn_frame.pack(pady=5)
        tk.Button(refresh_btn_frame, text="Refresh", font=FONT, command=self.refresh_tree, bg="#28a745", fg="white", width=15).pack()

        # Populate Treeview
        self.refresh_tree()

    def refresh_tree(self):
        """Refresh Treeview with restocking batch data."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        if self.db_conn:
            batches = get_inventory_batches(self.db_conn)
            if not batches:
                self.no_records_label.grid()  # Show "No records" message
            else:
                self.no_records_label.grid_remove()  # Hide message
                for row in batches:
                    # Format buying_price with commas for display
                    formatted_price = locale.format_string("%.2f", row[2], grouping=True)
                    self.tree.insert("", "end", values=(row[0], row[1], formatted_price, row[3], row[4]))

    def refresh_data(self):
        """Refresh data when frame is shown"""
        self.refresh_tree()

# For isolated testing (uncomment to test this page alone, then re-comment for full app)
# if __name__ == "__main__":
#     import sqlite3
#     test_root = ctk.CTk()
#     test_root.title("Test Restocking History")
#     test_root.geometry("800x600")
#     db_conn = sqlite3.connect("database.db")
#     db_conn.execute("PRAGMA foreign_keys = ON;")
#     frame = RestockingHistoryView(parent=test_root, controller=test_root, db_conn=db_conn)
#     frame.pack(fill="both", expand=True)
#     test_root.mainloop()