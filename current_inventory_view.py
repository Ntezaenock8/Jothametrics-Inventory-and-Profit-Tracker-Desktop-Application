import tkinter as tk
import customtkinter as ctk
from tkinter import ttk, font, messagebox

LOW_STOCK_THRESHOLD = 10  # Global limit for low stock warning

# --- Helper Functions (modified to accept conn) ---
def get_inventory(conn):
    """Fetch current inventory for Treeview with correct units from inventory_batches."""
    cursor = conn.cursor()
    # Updated query to get the unit from the most recent batch for each product
    cursor.execute("""
        SELECT 
            i.product_id, 
            p.product_name, 
            b.brand_name, 
            d.description_text,
            i.quantity, 
            COALESCE(latest_batch.unit_name, u.unit_name) as unit_name
        FROM inventory i
        JOIN products p ON i.product_id = p.product_id
        JOIN brands b ON p.brand_id = b.brand_id
        JOIN descriptions d ON p.description_id = d.description_id
        JOIN units_of_measurement u ON p.unit_id = u.unit_id
        LEFT JOIN (
            SELECT DISTINCT
                ib.product_id,
                u_batch.unit_name,
                ib.created_at,
                ROW_NUMBER() OVER (PARTITION BY ib.product_id ORDER BY ib.created_at DESC) as rn
            FROM inventory_batches ib
            JOIN units_of_measurement u_batch ON ib.unit_id = u_batch.unit_id
        ) latest_batch ON i.product_id = latest_batch.product_id AND latest_batch.rn = 1
    """)
    rows = cursor.fetchall()
    return [(f"{row[1]} - {row[2]} - {row[3]}", row[4], row[5]) for row in rows]

class CurrentInventoryView(ctk.CTkFrame):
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
        main_heading = ctk.CTkLabel(header_frame, text="Available Stock", 
                                    font=("Arial", 49, "bold"), text_color="white")
        main_heading.pack(pady=(0, 0))

        # --- Treeview for Inventory ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("product", "quantity", "unit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=FONT, rowheight=30)
        style.configure("Treeview.Heading", font=(FONT[0], FONT[1], "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("quantity", text="Quantity")
        self.tree.heading("unit", text="Unit of Measurement")
        self.tree.column("product", width=350, anchor="w")
        self.tree.column("quantity", width=80, anchor="center")
        self.tree.column("unit", width=80, anchor="center")
        self.tree.tag_configure("low_stock", background="#FF9999")  # Light red for low stock tag

        # Add vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # --- Message Label for No Records ---
        self.no_records_label = tk.Label(tree_frame, text="No inventory records found.", font=FONT, fg="red")
        self.no_records_label.grid(row=1, column=0, sticky="nsew", pady=10)
        self.no_records_label.grid_remove()  # Hide by default

        # --- Refresh Button ---
        refresh_btn_frame = tk.Frame(self)
        refresh_btn_frame.pack(pady=5)
        tk.Button(refresh_btn_frame, text="Refresh", font=FONT, command=self.refresh_tree, bg="#28a745", fg="white", width=15).pack()

        # Populate Treeview
        self.refresh_tree()

    def refresh_tree(self):
        """Refresh Treeview with current inventory data, highlighting low stock."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        if self.db_conn:
            inventory = get_inventory(self.db_conn)
            if not inventory:
                self.no_records_label.grid()  # Show "No records" message
            else:
                self.no_records_label.grid_remove()  # Hide message
                for row in inventory:
                    # Ensure quantity is treated as an integer
                    quantity = int(row[1])
                    # Apply low_stock tag if quantity < LOW_STOCK_THRESHOLD
                    tags = ("low_stock",) if quantity < LOW_STOCK_THRESHOLD else ()
                    self.tree.insert("", "end", values=row, tags=tags)
                    # Debug print to verify quantity and tag
                    print(f"Product: {row[0]}, Quantity: {quantity}, Unit: {row[2]}, Tags: {tags}")

    def refresh_data(self):
        """Refresh data when frame is shown"""
        self.refresh_tree()

# For isolated testing (uncomment to test this page alone, then re-comment for full app)
# if __name__ == "__main__":
#     test_root = ctk.CTk()
#     test_root.title("Test Current Inventory View")
#     test_root.geometry("800x600")
#     db_conn = sqlite3.connect("database.db")
#     db_conn.execute("PRAGMA foreign_keys = ON;")
#     frame = CurrentInventoryView(parent=test_root, controller=test_root, db_conn=db_conn)
#     frame.pack(fill="both", expand=True)
#     test_root.mainloop()