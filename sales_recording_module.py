import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font, messagebox
import sqlite3
from datetime import datetime
from data_cache import get_products
import locale
import os
import sys

# Set locale for currency formatting
try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:
    # Fallback if locale setting fails
    pass

def get_db_path(db_name="database.db"):
    """Get the correct database path whether running as script or executable"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(__file__)
    return os.path.join(base_path, db_name)

class SalesRecordingModule(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        # Initialize variables
        self.sale_id_var = tk.StringVar()
        self.product_var = tk.StringVar()
        self.quantity_var = tk.StringVar()
        self.selling_price_var = tk.StringVar()
        self.sale_date_var = tk.StringVar(value=datetime.today().strftime("%Y-%m-%d"))
        self.unit_var = tk.StringVar()
        self.search_var = tk.StringVar()
        
        # Initialize state variables
        self.is_treeview_cleared = True
        self.has_unsaved_changes = False
        
        # Initialize products and product map
        try:
            self.products = get_products()
            self.product_map = {p[0]: p[1] for p in self.products}
        except Exception as e:
            print(f"Error loading products: {e}")
            self.products = []
            self.product_map = {}
        
        self.setup_ui()
        self.setup_change_tracking()

    def refresh_products(self):
        from data_cache import load_products_to_cache, get_products
        load_products_to_cache()
        self.products = get_products()
        self.product_map = {p[0]: p[1] for p in self.products}
        self.product_combo['values'] = [p[0] for p in self.products]

    def refresh_data(self):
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
            text="Sales Recording Module", 
            font=("Arial", 20, "bold"), 
            text_color="white"
        )
        main_heading.pack(side="left", expand=True)

        # Sales History button
        history_btn = ctk.CTkButton(
            header_frame, 
            text="Sales History", 
            fg_color="#15125D", 
            hover_color="#1E1A7A",
            corner_radius=8, 
            font=("Segoe UI", 12, "bold"), 
            width=120, 
            height=30,
            text_color="white",
            command=self.show_sales_history
        )
        history_btn.pack(side="left", padx=10)

        # Define custom font
        self.custom_font = font.Font(family="Segoe UI", size=13)

        # --- Form Frame ---
        form = tk.Frame(self)
        form.pack(pady=(10, 5))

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

        # Quantity Sold
        tk.Label(form, text="Quantity Sold", font=self.custom_font).grid(row=2, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.quantity_var, font=self.custom_font, width=20).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        # Selling Price
        tk.Label(form, text="Selling Price", font=self.custom_font).grid(row=3, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.selling_price_var, font=self.custom_font, width=20).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        # Sale Date
        tk.Label(form, text="Sale Date (YYYY-MM-DD)", font=self.custom_font).grid(row=4, column=0, sticky="e", padx=5, pady=5)
        tk.Entry(form, textvariable=self.sale_date_var, font=self.custom_font, width=20).grid(row=4, column=1, sticky="w", padx=5, pady=5)

        # Unit of Measurement Combobox
        tk.Label(form, text="Unit of Measurement", font=self.custom_font).grid(row=5, column=0, sticky="e", padx=5, pady=5)
        self.unit_combo = ttk.Combobox(form, textvariable=self.unit_var, font=self.custom_font, width=20)
        self.unit_combo.grid(row=5, column=1, sticky="w", padx=5, pady=5)
        self.unit_combo['values'] = self.get_units()

        # --- Save Button Frame ---
        save_btn_frame = tk.Frame(self)
        save_btn_frame.pack(pady=(5, 5))
        ctk.CTkButton(
            save_btn_frame, 
            text="Record Sale", 
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), 
            command=self.save_data, 
            fg_color="#074E18", 
            hover_color="#09B141", 
            width=120, 
            height=40
        ).pack()

        # --- Edit/Delete/Refresh Button Frame ---
        edit_delete_btn_frame = tk.Frame(self)
        edit_delete_btn_frame.pack(side="bottom", pady=(5, 10))
        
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

        columns = ("product", "quantity_sold", "selling_price", "sale_date", "unit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=self.custom_font)
        style.configure("Treeview.Heading", font=(self.custom_font.cget("family"), self.custom_font.cget("size"), "bold"))

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("quantity_sold", text="Quantity Sold")
        self.tree.heading("selling_price", text="Selling Price")
        self.tree.heading("sale_date", text="Sale Date")
        self.tree.heading("unit", text="Unit of Measurement")
        self.tree.column("product", width=300, anchor="w")
        self.tree.column("quantity_sold", width=100, anchor="center")
        self.tree.column("selling_price", width=150, anchor="center")
        self.tree.column("sale_date", width=150, anchor="center")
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
        self.selling_price_var.trace_add("write", self.mark_changes)
        self.sale_date_var.trace_add("write", self.mark_changes)
        self.unit_var.trace_add("write", self.mark_changes)

    def mark_changes(self, *args):
        """Mark that changes have been made"""
        if (self.product_var.get() or self.quantity_var.get() or 
            self.selling_price_var.get() or self.sale_date_var.get() or 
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

    def show_sales_history(self):
        """Navigate to sales history view"""
        if self.has_unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before navigating?"):
                self.save_data()
        self.controller.show_frame("SalesHistory")
        

    # Helper methods
    def get_units(self):
        """Fetch all units for Combobox."""
        if not self.db_conn:
            return []
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("SELECT unit_name FROM units_of_measurement")
            rows = cursor.fetchall()
            return [row[0] for row in rows]
        except sqlite3.Error as e:
            print(f"Error fetching units: {e}")
            return []

    def get_sales(self):
        """Fetch sales for Treeview."""
        if not self.db_conn:
            return []
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("""
                SELECT s.sale_id, p.product_name, b.brand_name, d.description_text,
                       s.quantity_sold, s.selling_price, s.sale_date, u.unit_name
                FROM sales s
                JOIN products p ON s.product_id = p.product_id
                JOIN brands b ON p.brand_id = b.brand_id
                JOIN descriptions d ON p.description_id = d.description_id
                JOIN units_of_measurement u ON s.unit_id = u.unit_id
                ORDER BY s.sale_date DESC
            """)
            rows = cursor.fetchall()
            return [(row[0], f"{row[1]} - {row[2]} - {row[3]}", row[4], row[5], row[6], row[7]) for row in rows]
        except sqlite3.Error as e:
            print(f"Error fetching sales: {e}")
            return []

    def save_sale(self, sale_id, product_id, quantity_sold, selling_price, sale_date, unit_name):
        """Save or update sale data in sales and sale_batches, update inventory."""
        if not self.db_conn:
            messagebox.showerror("Database Error", "No database connection.")
            return False
        
        cursor = self.db_conn.cursor()
        try:
            self.db_conn.execute("BEGIN TRANSACTION")
            
            # Get unit_id
            cursor.execute("SELECT unit_id FROM units_of_measurement WHERE unit_name = ?", (unit_name,))
            unit_result = cursor.fetchone()
            if not unit_result:
                # Create new unit if it doesn't exist
                cursor.execute("INSERT INTO units_of_measurement (unit_name) VALUES (?)", (unit_name,))
                unit_id = cursor.lastrowid
            else:
                unit_id = unit_result[0]
            
            # Check inventory stock
            cursor.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product_id,))
            inventory = cursor.fetchone()
            inventory_quantity = inventory[0] if inventory else 0
            
            # Validate sale_id for edits
            is_edit = False
            old_quantity_sold = 0
            if sale_id:
                try:
                    sale_id = int(sale_id)
                    is_edit = True
                    # Get old quantity for inventory adjustment
                    cursor.execute("SELECT quantity_sold FROM sales WHERE sale_id = ?", (sale_id,))
                    old_sale = cursor.fetchone()
                    if old_sale:
                        old_quantity_sold = old_sale[0]
                    else:
                        messagebox.showerror("Invalid Sale", "Sale record not found.")
                        self.db_conn.rollback()
                        return False
                except ValueError:
                    messagebox.showerror("Invalid Sale ID", "Sale ID is invalid.")
                    self.db_conn.rollback()
                    return False
            
            if is_edit:
                # For edits, check if we have enough stock considering the adjustment
                net_change = quantity_sold - old_quantity_sold
                if inventory_quantity < net_change:
                    messagebox.showerror("Insufficient Stock", "Not enough stock in inventory for this update.")
                    self.db_conn.rollback()
                    return False
                
                # Update sale record
                cursor.execute("""
                    UPDATE sales
                    SET product_id = ?, selling_price = ?, quantity_sold = ?, sale_date = ?, unit_id = ?
                    WHERE sale_id = ?
                """, (product_id, selling_price, quantity_sold, sale_date, unit_id, sale_id))
                
                # Update inventory (subtract net change)
                new_inventory = inventory_quantity - net_change
                cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_inventory, product_id))
                
                # Update sale_batches if exists
                cursor.execute("SELECT batch_id FROM sale_batches WHERE sale_id = ?", (sale_id,))
                sale_batch = cursor.fetchone()
                if sale_batch:
                    # Get buying price for this product
                    cursor.execute("SELECT buying_price FROM inventory_batches WHERE product_id = ? LIMIT 1", (product_id,))
                    batch_info = cursor.fetchone()
                    buying_price = batch_info[0] if batch_info else 0
                    
                    cursor.execute("""
                        UPDATE sale_batches
                        SET quantity_used = ?, buying_price = ?
                        WHERE sale_id = ?
                    """, (quantity_sold, buying_price, sale_id))
            else:
                # For new sales, check stock availability
                if inventory_quantity < quantity_sold:
                    messagebox.showerror("Insufficient Stock", "Not enough stock in inventory.")
                    self.db_conn.rollback()
                    return False
                
                # Insert new sale record
                cursor.execute("""
                    INSERT INTO sales (product_id, selling_price, quantity_sold, sale_date, unit_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (product_id, selling_price, quantity_sold, sale_date, unit_id))
                sale_id = cursor.lastrowid
                
                # Update inventory
                new_inventory = inventory_quantity - quantity_sold
                cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_inventory, product_id))
                
                # Create sale_batch record
                cursor.execute("SELECT batch_id, buying_price FROM inventory_batches WHERE product_id = ? LIMIT 1", (product_id,))
                batch = cursor.fetchone()
                if batch:
                    batch_id, buying_price = batch
                    cursor.execute("""
                        INSERT INTO sale_batches (sale_id, batch_id, quantity_used, buying_price, unit_id)
                        VALUES (?, ?, ?, ?, ?)
                    """, (sale_id, batch_id, quantity_sold, buying_price, unit_id))
            
            self.db_conn.commit()
            return True
            
        except sqlite3.Error as e:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Error saving sale: {e}")
            return False

    def delete_sale(self, sale_id, product_id, quantity_sold):
        """Delete a sale and update inventory quantity."""
        if not self.db_conn:
            messagebox.showerror("Database Error", "No database connection.")
            return False
        
        cursor = self.db_conn.cursor()
        try:
            self.db_conn.execute("BEGIN TRANSACTION")
            
            # Delete from sale_batches first (foreign key constraint)
            cursor.execute("DELETE FROM sale_batches WHERE sale_id = ?", (sale_id,))
            
            # Delete from sales
            cursor.execute("DELETE FROM sales WHERE sale_id = ?", (sale_id,))
            
            # Update inventory (add back the sold quantity)
            cursor.execute("SELECT quantity FROM inventory WHERE product_id = ?", (product_id,))
            existing = cursor.fetchone()
            if existing:
                new_quantity = existing[0] + quantity_sold
                cursor.execute("UPDATE inventory SET quantity = ? WHERE product_id = ?", (new_quantity, product_id))
            else:
                # If no inventory record exists, create one
                cursor.execute("INSERT INTO inventory (product_id, quantity) VALUES (?, ?)", (product_id, quantity_sold))
            
            self.db_conn.commit()
            return True
            
        except sqlite3.Error as e:
            self.db_conn.rollback()
            messagebox.showerror("Database Error", f"Error deleting sale: {e}")
            return False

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
        """Edit selected sale from treeview"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a sale to edit.")
            return
        
        # Get the selected item and its values
        selected_item = selected[0]
        values = self.tree.item(selected_item)['values']
        
        if not self.db_conn:
            messagebox.showerror("Database Error", "No database connection.")
            return
        
        # Fetch sale_id
        cursor = self.db_conn.cursor()
        try:
            cursor.execute("""
                SELECT s.sale_id
                FROM sales s
                JOIN products p ON s.product_id = p.product_id
                JOIN brands b ON p.brand_id = b.brand_id
                JOIN descriptions d ON p.description_id = d.description_id
                JOIN units_of_measurement u ON s.unit_id = u.unit_id
                WHERE p.product_name || ' - ' || b.brand_name || ' - ' || d.description_text = ?
                AND s.quantity_sold = ? AND s.selling_price = ? AND s.sale_date = ? AND u.unit_name = ?
            """, (values[0], values[1], float(str(values[2]).replace(',', '')), values[3], values[4]))
            sale_id = cursor.fetchone()
            
            if sale_id:
                # Populate the form fields
                self.sale_id_var.set(sale_id[0])
                self.product_var.set(values[0])
                self.quantity_var.set(str(values[1]))
                self.selling_price_var.set(str(float(str(values[2]).replace(',', ''))))  # Remove formatting for editing
                self.sale_date_var.set(values[3])
                self.unit_var.set(values[4])
                
                # Remove the selected item from the preview table
                self.tree.delete(selected_item)
                
                self.has_unsaved_changes = False
            else:
                messagebox.showerror("Error", "Could not find sale record.")
        except (sqlite3.Error, ValueError) as e:
            messagebox.showerror("Error", f"Error editing sale: {e}")

    def delete_selected(self):
        """Delete selected sale"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a sale to delete.")
            return
        
        values = self.tree.item(selected[0])['values']
        
        if not self.db_conn:
            messagebox.showerror("Database Error", "No database connection.")
            return
        
        cursor = self.db_conn.cursor()
        try:
            cursor.execute("""
                SELECT s.sale_id, s.product_id, s.quantity_sold
                FROM sales s
                JOIN products p ON s.product_id = p.product_id
                JOIN brands b ON p.brand_id = b.brand_id
                JOIN descriptions d ON p.description_id = d.description_id
                JOIN units_of_measurement u ON s.unit_id = u.unit_id
                WHERE p.product_name || ' - ' || b.brand_name || ' - ' || d.description_text = ?
                AND s.quantity_sold = ? AND s.selling_price = ? AND s.sale_date = ? AND u.unit_name = ?
            """, (values[0], values[1], float(str(values[2]).replace(',', '')), values[3], values[4]))
            result = cursor.fetchone()
            
            if result:
                sale_id, product_id, quantity_sold = result
                if messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this sale?"):
                    if self.delete_sale(sale_id, product_id, quantity_sold):
                        self.refresh_tree(fetch_data=not self.is_treeview_cleared)
                        self.clear_form()
                        self.has_unsaved_changes = False
            else:
                messagebox.showerror("Error", "Could not find sale record.")
        except (sqlite3.Error, ValueError) as e:
            messagebox.showerror("Error", f"Error deleting sale: {e}")

    def save_data(self):
        """Save sale data"""
        # Validate inputs
        product_display = self.product_var.get().strip()
        if not product_display:
            messagebox.showerror("Missing Data", "Please select a product.")
            return
        
        product_id = self.product_map.get(product_display)
        if not product_id:
            messagebox.showerror("Invalid Product", "Selected product is invalid.")
            return
        
        quantity_sold = self.quantity_var.get().strip()
        try:
            quantity_sold = int(quantity_sold)
            if quantity_sold <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Quantity sold must be a positive integer.")
            return
        
        selling_price = self.selling_price_var.get().strip().replace(',', '')
        try:
            selling_price = float(selling_price)
            if selling_price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Price", "Selling price must be a non-negative number.")
            return
        
        sale_date = self.sale_date_var.get().strip()
        try:
            datetime.strptime(sale_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Sale date must be in YYYY-MM-DD format (e.g., 2025-07-19).")
            return
        
        unit_name = self.unit_var.get().strip()
        if not unit_name:
            messagebox.showerror("Missing Data", "Please select or enter a unit of measurement.")
            return
        
        # Save or update sale
        sale_id = self.sale_id_var.get()
        if self.save_sale(sale_id, product_id, quantity_sold, selling_price, sale_date, unit_name):
            if self.is_treeview_cleared:
                # Append only the new sale to Treeview
                try:
                    formatted_price = locale.format_string("%.2f", selling_price, grouping=True)
                except:
                    formatted_price = f"{selling_price:.2f}"
                self.tree.insert("", "end", values=(product_display, quantity_sold, formatted_price, sale_date, unit_name))
            else:
                self.refresh_tree(fetch_data=True)
            self.clear_form()
            self.has_unsaved_changes = False
            messagebox.showinfo("Success", "Sale recorded successfully!")

    def clear_form(self):
        """Clear all form fields"""
        self.sale_id_var.set("")
        self.product_var.set("")
        self.quantity_var.set("")
        self.selling_price_var.set("")
        self.sale_date_var.set(datetime.today().strftime("%Y-%m-%d"))  # Set to current date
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
            for row in self.get_sales():
                # Format selling_price with commas for display
                try:
                    formatted_price = locale.format_string("%.2f", row[3], grouping=True)
                except:
                    formatted_price = f"{row[3]:.2f}"
                self.tree.insert("", "end", values=(row[1], row[2], formatted_price, row[4], row[5]))