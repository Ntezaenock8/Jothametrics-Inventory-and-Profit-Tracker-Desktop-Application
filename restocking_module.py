import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font, messagebox
import sqlite3
from datetime import datetime
from data_cache import get_products
import locale

# Set locale for currency formatting
locale.setlocale(locale.LC_ALL, '')

DB_NAME = "database.db"

class RestockingModule(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        # Initialize variables
        self.batch_id_var = tk.StringVar()
        self.product_var = tk.StringVar()
        self.quantity_var = tk.StringVar()
        self.buying_price_var = tk.StringVar()
        self.purchase_date_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.unit_var = tk.StringVar()
        self.search_var = tk.StringVar()
        
        # Initialize state variables
        self.is_treeview_cleared = True
        self.has_unsaved_changes = False
        
        # Initialize products and product map
        self.products = get_products()
        self.product_map = {p[0]: p[1] for p in self.products}
        
        self.setup_ui()
        
        # Setup change tracking
        self.setup_change_tracking()

    def refresh_products(self):
        """Reload product cache and update product combo box."""
        from data_cache import load_products_to_cache, get_products
        load_products_to_cache()
        self.products = get_products()
        self.product_map = {p[0]: p[1] for p in self.products}
        self.product_combo['values'] = [p[0] for p in self.products]

    def refresh_data(self):
        """Called by main_app when frame is shown."""
        self.refresh_products()
    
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
            text="Restocking Module", 
            font=("Arial", 20, "bold"), 
            text_color="white"
        )
        main_heading.pack(side="left", expand=True)

        # Current Stock button
        stock_btn = ctk.CTkButton(
            header_frame, 
            text="Current Stock", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=8, 
            font=("Segoe UI", 12, "bold"), 
            width=120, 
            height=30,
            text_color="white",
            command=self.show_current_stock
        )
        stock_btn.pack(side="left", padx=5)

        # Restocking History button
        history_btn = ctk.CTkButton(
            header_frame, 
            text="Restocking History", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=8, 
            font=("Segoe UI", 12, "bold"), 
            width=120, 
            height=30,
            text_color="white",
            command=self.show_restocking_history
        )
        history_btn.pack(side="left", padx=10)

        # Define custom font
        self.custom_font = font.Font(family="Segoe UI", size=13)

        # --- Form Frame ---
        form = tk.Frame(self)
        form.pack(pady=(10, 5))  # Reduced bottom padding

        # Search Product and Product Combobox
        tk.Label(form, text="Search Product", font=self.custom_font).grid(row=0, column=0, sticky="e", padx=5, pady=5)
        product_frame = tk.Frame(form)
        product_frame.grid(row=0, column=1, rowspan=2, sticky="w", padx=5, pady=5)

        self.search_entry = tk.Entry(product_frame, textvariable=self.search_var, font=self.custom_font, width=50)
        self.search_entry.grid(row=0, column=0, padx=5, pady=2)

        tk.Label(form, text="Product", font=self.custom_font).grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.product_combo = ttk.Combobox(product_frame, textvariable=self.product_var, font=self.custom_font, width=50, state="readonly")
        self.product_combo.grid(row=1, column=0, padx=5, pady=2)
        self.product_combo['values'] = [p[0] for p in self.products]

        # Bind search events
        self.search_entry.bind("<KeyRelease>", self.update_combobox)
        self.search_entry.bind("<Return>", self.open_combobox_dropdown)

        # Quantity
        tk.Label(form, text="Quantity", font=self.custom_font).grid(row=2, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.quantity_var, font=self.custom_font, width=20).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        # Buying Price
        tk.Label(form, text="Buying Price", font=self.custom_font).grid(row=3, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.buying_price_var, font=self.custom_font, width=20).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        # Purchase Date
        tk.Label(form, text="Purchase Date (YYYY-MM-DD)", font=self.custom_font).grid(row=4, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.purchase_date_var, font=self.custom_font, width=20).grid(row=4, column=1, sticky="w", padx=5, pady=5)

        # Unit of Measurement Combobox
        tk.Label(form, text="Unit of Measurement", font=self.custom_font).grid(row=5, column=0, sticky="e", padx=5, pady=5)
        self.unit_combo = ttk.Combobox(form, textvariable=self.unit_var, font=self.custom_font, width=20)
        self.unit_combo.grid(row=5, column=1, sticky="w", padx=5, pady=5)
        self.unit_combo['values'] = self.get_units()

        # --- Save Button Frame ---
        save_btn_frame = tk.Frame(self)
        save_btn_frame.pack(pady=(5, 5))  # Reduced padding
        ctk.CTkButton(
            save_btn_frame, 
            text="Save Stock", 
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
            command=self.save_data, 
            fg_color="#074E18", 
            hover_color="#09B141", 
            width=120, 
            height=40
        ).pack()

        # --- Edit/Delete/Refresh Button Frame ---
        edit_delete_btn_frame = tk.Frame(self)
        edit_delete_btn_frame.pack(side="bottom", pady=(5, 10))  # Pack at bottom first
        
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
        
        ctk.CTkButton(
            edit_delete_btn_frame, 
            text="Refresh", 
            font=("Segoe UI", 14, "bold"), 
            command=self.clear_treeview, 
            fg_color="#074E18", 
            hover_color="#09B141", 
            width=120, 
            height=40, 
            text_color="white"
        ).pack(side="left", padx=5)

        # --- Treeview for Preview ---
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))

        columns = ("product", "quantity", "buying_price", "purchase_date", "unit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=self.custom_font)
        style.configure("Treeview.Heading", font=(self.custom_font.cget("family"), self.custom_font.cget("size"), "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("quantity", text="Quantity")
        self.tree.heading("buying_price", text="Buying Price")
        self.tree.heading("purchase_date", text="Purchase Date")
        self.tree.heading("unit", text="Unit of Measurement")
        self.tree.column("product", width=300, anchor="w")
        self.tree.column("quantity", width=100, anchor="center")
        self.tree.column("buying_price", width=150, anchor="center")
        self.tree.column("purchase_date", width=150, anchor="center")
        self.tree.column("unit", width=100, anchor="center")

        # Add vertical scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

    def setup_change_tracking(self):
        """Setup change tracking for form fields"""
        self.product_var.trace_add("write", self.mark_changes)
        self.quantity_var.trace_add("write", self.mark_changes)
        self.buying_price_var.trace_add("write", self.mark_changes)
        self.purchase_date_var.trace_add("write", self.mark_changes)
        self.unit_var.trace_add("write", self.mark_changes)

    def mark_changes(self, *args):
        """Mark that changes have been made"""
        if (self.product_var.get() or self.quantity_var.get() or 
            self.buying_price_var.get() or self.purchase_date_var.get() or 
            self.unit_var.get()):
            self.has_unsaved_changes = True

    # Navigation methods
    def go_back(self):
        """Navigate back to dashboard"""
        if self.has_unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before going back?"):
                self.save_data()
            else:
                self.clear_treeview()
        self.controller.show_frame("JothaMetricsDashboard")

    def show_current_stock(self):
        """Navigate to current stock view"""
        self.controller.show_frame("CurrentInventoryView")

    def show_restocking_history(self):
        """Navigate to restocking history view"""
        self.controller.show_frame("RestockingHistoryView")

    # Helper methods
    def get_units(self):
        """Fetch all units for Combobox."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        cursor.execute("SELECT unit_name FROM units_of_measurement")
        rows = cursor.fetchall()
        conn.close()
        return [row[0] for row in rows]

    def get_batches(self):
        """Fetch inventory_batches for Treeview."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ib.batch_id, p.product_name, b.brand_name, d.description_text,
                   ib.quantity, ib.buying_price, ib.purchase_date, u.unit_name
            FROM inventory_batches ib
            JOIN products p ON ib.product_id = p.product_id
            JOIN brands b ON p.brand_id = b.brand_id
            JOIN descriptions d ON p.description_id = d.description_id
            JOIN units_of_measurement u ON ib.unit_id = u.unit_id
        """)
        rows = cursor.fetchall()
        conn.close()
        return [(row[0], f"{row[1]} - {row[2]} - {row[3]}", row[4], row[5], row[6], row[7]) for row in rows]

    def save_restock(self, batch_id, product_id, quantity, buying_price, purchase_date, unit_name):
        """Save or update restocking data in inventory_batches and update inventory."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")
            # Get unit_id
            cursor.execute("SELECT unit_id FROM units_of_measurement WHERE unit_name = ?", (unit_name,))
            unit_id = cursor.fetchone()
            if not unit_id:
                cursor.execute("INSERT INTO units_of_measurement (unit_name) VALUES (?)", (unit_name,))
                unit_id = (cursor.lastrowid,)
            
            if batch_id:  # Update existing batch
                # Get old quantity for inventory adjustment
                cursor.execute("SELECT quantity FROM inventory_batches WHERE batch_id = ?", (batch_id,))
                old_quantity = cursor.fetchone()[0]
                cursor.execute("""
                    UPDATE inventory_batches
                    SET product_id = ?, buying_price = ?, quantity = ?, purchase_date = ?, unit_id = ?
                    WHERE batch_id = ?
                """, (product_id, buying_price, quantity, purchase_date, unit_id[0], batch_id))
                # Adjust inventory
                cursor.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product_id,))
                existing = cursor.fetchone()
                if existing:
                    new_quantity = existing[0] - old_quantity + quantity
                    cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_quantity, product_id))
            else:  # Insert new batch
                cursor.execute("""
                    INSERT INTO inventory_batches (product_id, buying_price, quantity, purchase_date, unit_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (product_id, buying_price, quantity, purchase_date, unit_id[0]))
                # Update or insert into inventory
                cursor.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product_id,))
                existing = cursor.fetchone()
                if existing:
                    new_quantity = existing[0] + quantity
                    cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_quantity, product_id))
                else:
                    cursor.execute("INSERT INTO inventory (product_id, quantity) VALUES (?, ?)", (product_id, quantity))
            
            conn.commit()
            return True
        except sqlite3.OperationalError as e:
            conn.rollback()
            messagebox.showerror("Database Error", f"Error saving restock: {e}")
            return False
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror("Database Error", f"Error saving restock: {e}")
            return False
        finally:
            conn.close()

    def delete_batch(self, batch_id, product_id, quantity):
        """Delete a batch and update inventory quantity."""
        conn = sqlite3.connect(DB_NAME, timeout=10)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION")
            # Delete from inventory_batches
            cursor.execute("DELETE FROM inventory_batches WHERE batch_id = ?", (batch_id,))
            # Update inventory
            cursor.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product_id,))
            existing = cursor.fetchone()
            if existing:
                new_quantity = existing[0] - quantity
                if new_quantity > 0:
                    cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_quantity, product_id))
                else:
                    cursor.execute("DELETE FROM inventory WHERE product_id = ?", (product_id,))
            conn.commit()
            return True
        except sqlite3.OperationalError as e:
            conn.rollback()
            messagebox.showerror("Database Error", f"Error deleting batch: {e}")
            return False
        except sqlite3.Error as e:
            conn.rollback()
            messagebox.showerror("Database Error", f"Error deleting batch: {e}")
            return False
        finally:
            conn.close()

    # UI Event handlers
    def update_combobox(self, event=None):
        """Filter Combobox based on search input."""
        search_text = self.search_var.get().strip().lower()
        filtered_products = [(p[0], p[1]) for p in self.products if search_text in p[0].lower()]
        self.product_combo['values'] = [p[0] for p in filtered_products]
        # Update product_map with filtered products
        self.product_map = {p[0]: p[1] for p in filtered_products}
        if filtered_products and not self.product_var.get() in [p[0] for p in filtered_products]:
            self.product_combo.set("")

    def open_combobox_dropdown(self, event=None):
        """Open Combobox dropdown after filtering."""
        self.update_combobox()  # Ensure filter is applied
        if self.product_combo['values']:  # Only open if there are filtered products
            self.product_combo.focus()  # Set focus to Combobox
            self.product_combo.event_generate("<Button-1>", x=0, y=0)  # Simulate click to open dropdown

    def edit_selected(self):
        """Edit selected batch from treeview"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a batch to edit.")
            return
        
        # Get the selected item and its values
        selected_item = selected[0]
        values = self.tree.item(selected_item)['values']
        
        # Fetch batch_id
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ib.batch_id
            FROM inventory_batches ib
            JOIN products p ON ib.product_id = p.product_id
            JOIN brands b ON p.brand_id = b.brand_id
            JOIN descriptions d ON p.description_id = d.description_id
            JOIN units_of_measurement u ON ib.unit_id = u.unit_id
            WHERE p.product_name || ' - ' || b.brand_name || ' - ' || d.description_text = ?
            AND ib.quantity = ? AND ib.buying_price = ? AND ib.purchase_date = ? AND u.unit_name = ?
        """, (values[0], values[1], float(values[2].replace(',', '')), values[3], values[4]))
        batch_id = cursor.fetchone()
        conn.close()
        
        if batch_id:
            # Populate the form fields
            self.batch_id_var.set(batch_id[0])
            self.product_var.set(values[0])
            self.quantity_var.set(str(values[1]))
            self.buying_price_var.set(str(float(values[2].replace(',', ''))))  # Remove formatting for editing
            self.purchase_date_var.set(values[3])
            self.unit_var.set(values[4])
            
            # Remove the selected item from the preview table
            self.tree.delete(selected_item)
            
            self.has_unsaved_changes = False

    def delete_selected(self):
        """Delete selected batch"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a batch to delete.")
            return
        values = self.tree.item(selected[0])['values']
        conn = sqlite3.connect(DB_NAME, timeout=10)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ib.batch_id, ib.product_id, ib.quantity
            FROM inventory_batches ib
            JOIN products p ON ib.product_id = p.product_id
            JOIN brands b ON p.brand_id = b.brand_id
            JOIN descriptions d ON p.description_id = d.description_id
            JOIN units_of_measurement u ON ib.unit_id = u.unit_id
            WHERE p.product_name || ' - ' || b.brand_name || ' - ' || d.description_text = ?
            AND ib.quantity = ? AND ib.buying_price = ? AND ib.purchase_date = ? AND u.unit_name = ?
        """, (values[0], values[1], float(values[2].replace(',', '')), values[3], values[4]))
        result = cursor.fetchone()
        conn.close()
        if result:
            batch_id, product_id, quantity = result
            if messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this batch?"):
                if self.delete_batch(batch_id, product_id, quantity):
                    self.refresh_tree(fetch_data=not self.is_treeview_cleared)
                    self.clear_form()
                    self.has_unsaved_changes = False

    def save_data(self):
        """Save restocking data"""
        # Validate inputs
        product_display = self.product_var.get().strip()
        if not product_display:
            messagebox.showerror("Missing Data", "Please select a product.")
            return
        product_id = self.product_map.get(product_display)
        if not product_id:
            messagebox.showerror("Invalid Product", "Selected product is invalid.")
            return
        
        quantity = self.quantity_var.get().strip()
        try:
            quantity = int(quantity)
            if quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Quantity must be a positive integer.")
            return
        
        buying_price = self.buying_price_var.get().strip().replace(',', '')
        try:
            buying_price = float(buying_price)
            if buying_price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Price", "Buying price must be a non-negative number.")
            return
        
        purchase_date = self.purchase_date_var.get().strip()
        try:
            datetime.strptime(purchase_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Purchase date must be in YYYY-MM-DD format (e.g., 2025-07-19).")
            return
        
        unit_name = self.unit_var.get().strip()
        if not unit_name:
            messagebox.showerror("Missing Data", "Please select or enter a unit of measurement.")
            return
        
        # Save or update batch
        batch_id = self.batch_id_var.get()
        if self.save_restock(batch_id, product_id, quantity, buying_price, purchase_date, unit_name):
            if self.is_treeview_cleared:
                # Append only the new batch to Treeview
                formatted_price = locale.format_string("%.2f", buying_price, grouping=True)
                self.tree.insert("", "end", values=(product_display, quantity, formatted_price, purchase_date, unit_name))
            else:
                self.refresh_tree(fetch_data=True)
            self.clear_form()
            self.has_unsaved_changes = False

    def clear_form(self):
        """Clear all form fields"""
        self.batch_id_var.set("")
        self.product_var.set("")
        self.quantity_var.set("")
        self.buying_price_var.set("")
        self.purchase_date_var.set(datetime.today().strftime("%Y-%m-%d"))  # Set to current date
        self.unit_var.set("")
        self.search_var.set("")  # Clear search field
        self.product_combo['values'] = [p[0] for p in self.products]  # Reset Combobox to full product list
        self.product_map = {p[0]: p[1] for p in self.products}  # Reset product map
        self.unit_combo['values'] = self.get_units()  # Reset to all units
        self.has_unsaved_changes = False

    def clear_treeview(self):
        """Clear Treeview without affecting database."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.is_treeview_cleared = True

    def refresh_tree(self, fetch_data=True):
        """Refresh Treeview, optionally fetching data from database."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        if fetch_data and not self.is_treeview_cleared:
            for row in self.get_batches():
                # Format buying_price with commas for display
                formatted_price = locale.format_string("%.2f", row[3], grouping=True)
                self.tree.insert("", "end", values=(row[1], row[2], formatted_price, row[4], row[5]))
            self.is_treeview_cleared = False