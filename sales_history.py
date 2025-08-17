import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font, messagebox
import sqlite3
from data_cache import get_products
import locale

# Set locale for currency formatting
locale.setlocale(locale.LC_ALL, '')

class SalesHistory(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        # Initialize products for potential future use
        self.products = get_products()
        
        # Define styling variables
        self.FONT = ("Segoe UI", 14)
        
        self.setup_ui()

    def setup_ui(self):
        """Setup the user interface"""
        self.configure(fg_color="#F5F5F5")
        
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
            command=lambda: self.controller.show_frame("SalesRecordingModule")
        )
        back_btn.pack(side="left", padx=30)

        # Main heading
        main_heading = ctk.CTkLabel(
            header_frame, 
            text="Sales History", 
            font=("Arial", 49, "bold"), 
            text_color="white"
        )
        main_heading.pack(pady=(0, 0))

        # --- Treeview Frame ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("product", "quantity_sold", "selling_price", "sale_date", "unit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=self.FONT, rowheight=30)
        style.configure("Treeview.Heading", font=(self.FONT[0], self.FONT[1], "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("quantity_sold", text="Quantity Sold")
        self.tree.heading("selling_price", text="Selling Price")
        self.tree.heading("sale_date", text="Sale Date")
        self.tree.heading("unit", text="Unit of Measurement")
        self.tree.column("product", width=350, anchor="w")
        self.tree.column("quantity_sold", width=80, anchor="center")
        self.tree.column("selling_price", width=120, anchor="center")
        self.tree.column("sale_date", width=120, anchor="center")
        self.tree.column("unit", width=80, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # --- No Records Label ---
        self.no_records_label = tk.Label(tree_frame, text="No sales records found.", font=self.FONT, fg="red")
        self.no_records_label.grid(row=1, column=0, sticky="nsew", pady=10)
        self.no_records_label.grid_remove()

        # --- Refresh Button ---
        refresh_btn_frame = tk.Frame(self)
        refresh_btn_frame.pack(pady=5)
        tk.Button(refresh_btn_frame, text="Refresh", font=self.FONT, command=self.refresh_tree, bg="#28a745", fg="white", width=15).pack()

        # Populate Treeview
        self.refresh_tree()

    def get_sales_history(self):
        """Fetch sales history for Treeview."""
        if not self.db_conn:
            return []
        cursor = self.db_conn.cursor()
        cursor.execute("""
            SELECT s.sale_id, p.product_name, b.brand_name, d.description_text,
                   s.quantity_sold, s.selling_price, s.sale_date, u.unit_name
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            JOIN brands b ON p.brand_id = b.brand_id
            JOIN descriptions d ON p.description_id = d.description_id
            JOIN units_of_measurement u ON s.unit_id = u.unit_id
            ORDER BY s.created_at DESC
        """)
        rows = cursor.fetchall()
        return [(f"{row[1]} - {row[2]} - {row[3]}", row[4], row[5], row[6], row[7]) for row in rows]

    def refresh_tree(self):
        """Refresh Treeview with sales history data."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        sales = self.get_sales_history()
        if not sales:
            self.no_records_label.grid()
        else:
            self.no_records_label.grid_remove()
            for row in sales:
                formatted_price = locale.format_string("%.2f", row[2], grouping=True)
                self.tree.insert("", "end", values=(row[0], row[1], formatted_price, row[3], row[4]))

    def refresh_data(self):
        """Refresh data when frame is shown"""
        self.refresh_tree()

    def go_back(self):
        """Navigate back to Dashboard."""
        self.controller.show_frame("JothaMetricsDashboard")

# For isolated testing
# if __name__ == "__main__":
#     import sqlite3
#     test_root = ctk.CTk()
#     test_root.title("Test Sales History")
#     test_root.geometry("800x600")
#     db_conn = sqlite3.connect("database.db")
#     db_conn.execute("PRAGMA foreign_keys = ON;")
#     frame = SalesHistory(parent=test_root, controller=test_root, db_conn=db_conn)
#     frame.pack(fill="both", expand=True)
#     test_root.mainloop()