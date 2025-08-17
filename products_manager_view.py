import customtkinter as ctk
from tkinter import messagebox, StringVar
from tkinter import ttk
import sqlite3
from data_cache import update_product_in_cache, remove_product_from_cache, load_products_to_cache

# --- Helper Functions (modified to accept conn) ---
def get_joined_data(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.product_name, b.brand_name, c.category_name, d.description_text, p.product_id
        FROM products p
        LEFT JOIN brands b ON p.brand_id = b.brand_id
        LEFT JOIN categories c ON p.category_id = c.category_id
        LEFT JOIN descriptions d ON p.description_id = d.description_id
        ORDER BY p.product_name ASC;
    """)
    rows = cursor.fetchall()
    # Handle NULL values
    return [(row[0] or "", row[1] or "", row[2] or "", row[3] or "", row[4]) for row in rows]

def update_product(conn, product_id, product_name, brand_name, category_name, description_text):
    cursor = conn.cursor()
    try:
        conn.execute("BEGIN TRANSACTION")
        # Get or create brand
        cursor.execute("SELECT brand_id FROM brands WHERE brand_name = ?", (brand_name,))
        brand_id = cursor.fetchone()
        if not brand_id:
            cursor.execute("INSERT INTO brands (brand_name) VALUES (?)", (brand_name,))
            brand_id = (cursor.lastrowid,)
        
        # Get or create category
        cursor.execute("SELECT category_id FROM categories WHERE category_name = ?", (category_name,))
        category_id = cursor.fetchone()
        if not category_id:
            cursor.execute("INSERT INTO categories (category_name) VALUES (?)", (category_name,))
            category_id = (cursor.lastrowid,)
        
        # Get or create description
        cursor.execute("SELECT description_id FROM descriptions WHERE description_text = ?", (description_text,))
        description_id = cursor.fetchone()
        if not description_id:
            cursor.execute("INSERT INTO descriptions (description_text) VALUES (?)", (description_text,))
            description_id = (cursor.lastrowid,)
        
        # Get old product data for cache update
        cursor.execute("""
            SELECT p.product_name, b.brand_name, d.description_text
            FROM products p
            LEFT JOIN brands b ON p.brand_id = b.brand_id
            LEFT JOIN descriptions d ON p.description_id = d.description_id
            WHERE p.product_id = ?
        """, (product_id,))
        old_data = cursor.fetchone()
        old_display = f"{old_data[0]} - {old_data[1]} - {old_data[2]}" if old_data else ""
        
        # Update product (preserve existing unit_id)
        cursor.execute("""
            UPDATE products
            SET product_name = ?, brand_id = ?, category_id = ?, description_id = ?
            WHERE product_id = ?
        """, (product_name, brand_id[0], category_id[0], description_id[0], product_id))
        
        # Update cache
        new_display = f"{product_name} - {brand_name} - {description_text}"
        update_product_in_cache(old_display, new_display, product_id)
        
        conn.commit()
    except sqlite3.OperationalError as e:
        conn.rollback()
        messagebox.showerror("Database Error", f"Error updating product: {e}")
    except sqlite3.Error as e:
        conn.rollback()
        messagebox.showerror("Database Error", f"Error updating product: {e}")
    finally:
        pass  # Connection not closed here; managed by MainApp

def delete_product(conn, product_id):
    cursor = conn.cursor()
    try:
        conn.execute("BEGIN TRANSACTION")
        # Get product data for cache removal
        cursor.execute("""
            SELECT p.product_name, b.brand_name, d.description_text
            FROM products p
            LEFT JOIN brands b ON p.brand_id = b.brand_id
            LEFT JOIN descriptions d ON p.description_id = d.description_id
            WHERE p.product_id = ?
        """, (product_id,))
        product_data = cursor.fetchone()
        product_display = f"{product_data[0]} - {product_data[1]} - {product_data[2]}" if product_data else ""
        
        # Check for related records
        cursor.execute("SELECT COUNT(*) FROM inventory WHERE product_id = ?", (product_id,))
        inventory_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM inventory_batches WHERE product_id = ?", (product_id,))
        batch_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM sales WHERE product_id = ?", (product_id,))
        sales_count = cursor.fetchone()[0]
        
        if inventory_count > 0 or batch_count > 0 or sales_count > 0:
            message = "This product has related records:\n"
            if inventory_count > 0:
                message += f"- {inventory_count} inventory record(s)\n"
            if batch_count > 0:
                message += f"- {batch_count} inventory batch record(s)\n"
            if sales_count > 0:
                message += f"- {sales_count} sales record(s)\n"
            message += "Deleting the product will not affect these records. Proceed?"
            if not messagebox.askyesno("Confirm Deletion", message):
                conn.rollback()
                return
        
        # Delete product (related records remain due to no ON DELETE CASCADE)
        cursor.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
        
        # Remove from cache
        if product_display:
            remove_product_from_cache(product_display)
        
        conn.commit()
    except sqlite3.OperationalError as e:
        conn.rollback()
        messagebox.showerror("Database Error", f"Error deleting product: {e}")
    except sqlite3.Error as e:
        conn.rollback()
        messagebox.showerror("Database Error", f"Error deleting product: {e}")
    finally:
        pass  # Connection not closed here; managed by MainApp

class ProductsManagerView(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        self.has_unsaved_changes = False

        # --- Variables ---
        self.product_id = StringVar()
        self.product_var = StringVar()
        self.brand_var = StringVar()
        self.category_var = StringVar()
        self.description_var = StringVar()

        self.product_var.trace_add("write", self.mark_changes)
        self.brand_var.trace_add("write", self.mark_changes)
        self.category_var.trace_add("write", self.mark_changes)
        self.description_var.trace_add("write", self.mark_changes)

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
                                 text_color="white", command=self.on_back)
        back_btn.pack(side="left", padx=30)

        # Main heading
        main_heading = ctk.CTkLabel(header_frame, text="Products Manager View", 
                                    font=("Arial", 49, "bold"), text_color="white")
        main_heading.pack(pady=(0, 0))

        # --- Treeview Setup ---
        columns = ("product", "brand", "category", "description")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=FONT, background="#FAFAFA", foreground="#333333", fieldbackground="#FAFAFA", rowheight=30)
        style.configure("Treeview.Heading", font=(FONT[0], FONT[1], "bold"), background="#E0E0E0", foreground="#333333")

        tree_frame = ctk.CTkFrame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", style="Treeview")
        self.tree.heading("product", text="Product")
        self.tree.heading("brand", text="Brand")
        self.tree.heading("category", text="Category")
        self.tree.heading("description", text="Description")
        for col in columns:
            self.tree.column(col, width=180, anchor="w")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

        # Populate Treeview
        self.refresh_tree()

        # --- Form Fields ---
        form = ctk.CTkFrame(self, fg_color="white")
        form.pack(pady=10)

        ctk.CTkLabel(form, text="Product", font=LABEL_FONT, text_color="#333333").grid(row=0, column=0, padx=5, pady=5)
        ctk.CTkEntry(form, textvariable=self.product_var, font=ENTRY_FONT, width=ENTRY_WIDTH, 
                     fg_color="#FAFAFA", text_color="#333333", border_color="#15125D", border_width=2).grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Brand", font=LABEL_FONT, text_color="#333333").grid(row=0, column=2, padx=5, pady=5)
        ctk.CTkEntry(form, textvariable=self.brand_var, font=ENTRY_FONT, width=ENTRY_WIDTH, 
                     fg_color="#FAFAFA", text_color="#333333", border_color="#15125D", border_width=2).grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkLabel(form, text="Category", font=LABEL_FONT, text_color="#333333").grid(row=1, column=0, padx=5, pady=5)
        ctk.CTkEntry(form, textvariable=self.category_var, font=ENTRY_FONT, width=ENTRY_WIDTH, 
                     fg_color="#FAFAFA", text_color="#333333", border_color="#15125D", border_width=2).grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Description", font=LABEL_FONT, text_color="#333333").grid(row=1, column=2, padx=5, pady=5)
        ctk.CTkEntry(form, textvariable=self.description_var, font=ENTRY_FONT, width=ENTRY_WIDTH, 
                     fg_color="#FAFAFA", text_color="#333333", border_color="#15125D", border_width=2).grid(row=1, column=3, padx=5, pady=5)

        # --- Buttons ---
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(pady=10)

        edit_btn = ctk.CTkButton(btn_frame, text="Edit", command=self.edit_selected, 
                                 fg_color="#007BFF", hover_color="#0056b3", 
                                 corner_radius=25, font=("Segoe UI", 14, "bold"), 
                                 width=120, height=45, text_color="white")
        edit_btn.pack(side="left", padx=5)

        delete_btn = ctk.CTkButton(btn_frame, text="Delete", command=self.delete_selected, 
                                   fg_color="#DC3545", hover_color="#E04B55", 
                                   corner_radius=25, font=("Segoe UI", 14, "bold"), 
                                   width=120, height=45, text_color="white")
        delete_btn.pack(side="left", padx=5)

        save_btn = ctk.CTkButton(btn_frame, text="Save", command=self.save_changes, 
                                 fg_color="#28A745", hover_color="#218838", 
                                 corner_radius=25, font=("Segoe UI", 14, "bold"), 
                                 width=120, height=45, text_color="white")
        save_btn.pack(side="left", padx=5)

    def mark_changes(self, *args):
        if self.product_id.get():  # Only mark changes if a product is selected
            self.has_unsaved_changes = True

    def refresh_tree(self):
        """Refresh the treeview with fresh data from database"""
        for row in self.tree.get_children():
            self.tree.delete(row)
        if self.db_conn:
            for row in get_joined_data(self.db_conn):
                self.tree.insert("", "end", values=row[:4])

    def refresh_data(self):
        """Refresh data when frame is shown - called by main_app.py"""
        # Reload product cache to ensure we have latest data
        try:
            load_products_to_cache()
            print("Product cache reloaded in ProductsManagerView")
        except Exception as e:
            print(f"Error reloading product cache: {e}")
        
        # Refresh the treeview
        self.refresh_tree()
        
        # Clear any selected data to avoid confusion
        self.clear_fields()

    def edit_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a product to edit.")
            return
        values = self.tree.item(selected[0])['values']
        if self.db_conn:
            cursor = self.db_conn.cursor()
            cursor.execute("""
                SELECT p.product_id
                FROM products p
                LEFT JOIN brands b ON p.brand_id = b.brand_id
                LEFT JOIN categories c ON p.category_id = c.category_id
                LEFT JOIN descriptions d ON p.description_id = d.description_id
                WHERE p.product_name = ? AND (b.brand_name = ? OR b.brand_name IS NULL)
                AND (c.category_name = ? OR c.category_name IS NULL)
                AND (d.description_text = ? OR d.description_text IS NULL)
            """, values)
            product_id_val = cursor.fetchone()
            if product_id_val:
                self.product_id.set(product_id_val[0])
                self.product_var.set(values[0])
                self.brand_var.set(values[1])
                self.category_var.set(values[2])
                self.description_var.set(values[3])
                self.has_unsaved_changes = False
            else:
                messagebox.showerror("Error", "Could not find product ID.")

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a product to delete.")
            return
        values = self.tree.item(selected[0])['values']
        if self.db_conn:
            cursor = self.db_conn.cursor()
            cursor.execute("""
                SELECT p.product_id
                FROM products p
                LEFT JOIN brands b ON p.brand_id = b.brand_id
                LEFT JOIN categories c ON p.category_id = c.category_id
                LEFT JOIN descriptions d ON p.description_id = d.description_id
                WHERE p.product_name = ? AND (b.brand_name = ? OR b.brand_name IS NULL)
                AND (c.category_name = ? OR c.category_name IS NULL)
                AND (d.description_text = ? OR d.description_text IS NULL)
            """, values)
            product_id_val = cursor.fetchone()
            if product_id_val:
                delete_product(self.db_conn, product_id_val[0])
                self.refresh_tree()
                self.clear_fields()
            else:
                messagebox.showerror("Error", "Could not find product ID.")

    def save_changes(self):
        pid = self.product_id.get()
        if not pid:
            messagebox.showwarning("No Selection", "Please select a product to edit before saving.")
            return
        if self.db_conn:
            update_product(self.db_conn, pid, self.product_var.get(), self.brand_var.get(), 
                          self.category_var.get(), self.description_var.get())
            self.refresh_tree()
            self.clear_fields()
            messagebox.showinfo("Success", "Changes saved successfully!")

    def clear_fields(self):
        self.product_id.set("")
        self.product_var.set("")
        self.brand_var.set("")
        self.category_var.set("")
        self.description_var.set("")
        self.has_unsaved_changes = False

    def on_back(self):
        if self.has_unsaved_changes:
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before going back?"):
                self.save_changes()
        self.controller.show_frame("ProductsOnBoardPage")

# For isolated testing (uncomment to test this page alone, then re-comment for full app)
# if __name__ == "__main__":
#     import sqlite3
#     test_root = ctk.CTk()
#     test_root.title("Test Products Manager View")
#     test_root.geometry("800x600")
#     db_conn = sqlite3.connect("database.db")
#     db_conn.execute("PRAGMA foreign_keys = ON;")
#     frame = ProductsManagerView(parent=test_root, controller=test_root, db_conn=db_conn)
#     frame.pack(fill="both", expand=True)
#     test_root.mainloop()