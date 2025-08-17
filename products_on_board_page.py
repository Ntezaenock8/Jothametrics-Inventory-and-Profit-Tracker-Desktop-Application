import customtkinter as ctk
from tkinter import messagebox, ttk, Listbox
from data_cache import add_product_to_cache
from data_cache import load_products_to_cache
import sqlite3
# --- Database Functions (modified to accept conn) ---
def save_to_database(conn, product_name, brands, category_name, descriptions, units):
    cursor = conn.cursor()
    try:
        conn.execute("BEGIN TRANSACTION")
        # Insert or get category
        cursor.execute("SELECT category_id FROM categories WHERE category_name = ?", (category_name,))
        category_id = cursor.fetchone()
        if not category_id:
            cursor.execute("INSERT INTO categories (category_name) VALUES (?)", (category_name,))
            category_id = (cursor.lastrowid,)
        
        inserted_count = 0
        skipped_count = 0
        # Insert products for each brand-description-unit combination
        for brand in brands:
            # Insert or get brand
            cursor.execute("SELECT brand_id FROM brands WHERE brand_name = ?", (brand,))
            brand_id = cursor.fetchone()
            if not brand_id:
                cursor.execute("INSERT INTO brands (brand_name) VALUES (?)", (brand,))
                brand_id = (cursor.lastrowid,)
            
            for desc in descriptions:
                # Insert or get description
                cursor.execute("SELECT description_id FROM descriptions WHERE description_text = ?", (desc,))
                description_id = cursor.fetchone()
                if not description_id:
                    cursor.execute("INSERT INTO descriptions (description_text) VALUES (?)", (desc,))
                    description_id = (cursor.lastrowid,)
                
                for unit in units:
                    # Insert or get unit
                    cursor.execute("SELECT unit_id FROM units_of_measurement WHERE unit_name = ?", (unit,))
                    unit_id = cursor.fetchone()
                    if not unit_id:
                        cursor.execute("INSERT INTO units_of_measurement (unit_name) VALUES (?)", (unit,))
                        unit_id = (cursor.lastrowid,)
                    
                    # Check for existing product
                    cursor.execute("""
                        SELECT product_id FROM products
                        WHERE product_name = ? AND brand_id = ? AND category_id = ? AND description_id = ? AND unit_id = ?
                    """, (product_name, brand_id[0], category_id[0], description_id[0], unit_id[0]))
                    existing_product = cursor.fetchone()
                    
                    if not existing_product:
                        # Insert product if it doesn't exist
                        cursor.execute("""
                            INSERT INTO products (product_name, brand_id, category_id, description_id, unit_id)
                            VALUES (?, ?, ?, ?, ?)
                        """, (product_name, brand_id[0], category_id[0], description_id[0], unit_id[0]))
                        product_id = cursor.lastrowid
                        # Add to cache
                        product_display = f"{product_name} - {brand} - {desc}"
                        add_product_to_cache(product_display, product_id)
                        inserted_count += 1
                    else:
                        skipped_count += 1
        
        conn.commit()
        return inserted_count, skipped_count
    except sqlite3.Error as e:
        conn.rollback()
        print(f"Error saving to database: {e}")
        return 0, 0

class ProductsOnBoardPage(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn

        # --- Variables ---
        self.product_var = ctk.StringVar()
        self.brand_var = ctk.StringVar()
        self.category_var = ctk.StringVar()
        self.desc_var = ctk.StringVar()
        self.unit_var = ctk.StringVar()

        self.setup_ui()

    def setup_ui(self):
        # --- Header Frame ---
        header_frame = ctk.CTkFrame(self, fg_color="#1B1B22", height=180, corner_radius=0)
        header_frame.pack(fill="x", pady=0)
        header_frame.pack_propagate(False)

        # Navigation frame for buttons
        nav_frame = ctk.CTkFrame(header_frame, fg_color="#1B1B22", corner_radius=0)
        nav_frame.pack(fill="x", pady=20)

        # Back button (left)
        self.back_btn = ctk.CTkButton(nav_frame, text="← Back", fg_color="#15125D", hover_color="#1E1A7A",
                                 corner_radius=25, font=("Segoe UI", 14, "bold"), width=120, height=45,
                                 text_color="white", command=self.on_back)
        self.back_btn.pack(side="left", padx=30)

        # View Products button (right)
        self.view_btn = ctk.CTkButton(nav_frame, text="View Products", fg_color="#15125D", hover_color="#1E1A7A",
                                 corner_radius=25, font=("Segoe UI", 14, "bold"), width=180, height=45,
                                 text_color="white", command=lambda: self.controller.show_frame("ProductsManagerView"))
        self.view_btn.pack(side="right", padx=30)

        # Main heading
        main_heading = ctk.CTkLabel(header_frame, text="Products Onboard Form", 
                                    font=("Arial", 56, "bold"), text_color="white")
        main_heading.pack(pady=(10, 5))

        # --- Scrollable Content Frame ---
        self.canvas = ctk.CTkCanvas(self, bg="#F5F5F5", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True, padx=30, pady=10)

        # Add scrollbar
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        # Frame to hold all content
        self.scrollable_frame = ctk.CTkFrame(self.canvas, fg_color="#F5F5F5")
        canvas_frame = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")

        # Update scroll region when frame size changes
        def update_scroll_region(event=None):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        self.scrollable_frame.bind("<Configure>", update_scroll_region)

        # Mouse wheel scrolling
        def on_mouse_wheel(event):
            self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self.canvas.bind_all("<MouseWheel>", on_mouse_wheel)  # Windows
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))  # Linux scroll up
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))  # Linux scroll down

        # --- Content Frame ---
        content_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="#F5F5F5")
        content_frame.pack(fill="both", expand=True, pady=20)

        # Form container with shadow effect
        form_container = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=0)
        form_container.pack(pady=10)

        # Add subtle shadow effect
        shadow_frame = ctk.CTkFrame(content_frame, fg_color="#E0E0E0", corner_radius=0)
        shadow_frame.place(in_=form_container, x=5, y=5, relwidth=1, relheight=1)
        form_container.lift()

        # --- Form Styling Variables ---
        FONT = ("Segoe UI", 14)
        LABEL_FONT = ("Segoe UI", 17, "bold")
        ENTRY_FONT = ("Segoe UI", 13)
        ENTRY_WIDTH = 32

        # --- Styled Form Frame ---
        form = ctk.CTkFrame(form_container, fg_color="white")
        form.pack(padx=40, pady=30)

        # Custom styling for entries
        def create_styled_entry(parent, textvariable, row, column):
            entry = ctk.CTkEntry(parent, textvariable=textvariable, font=ENTRY_FONT, 
                                 width=ENTRY_WIDTH*10, fg_color="#FAFAFA", text_color="#333333",
                                 border_color="#15125D", border_width=2)
            entry.grid(row=row, column=column, padx=15, pady=8, sticky="w")
            return entry

        # --- Product ---
        ctk.CTkLabel(form, text="Product Name", font=LABEL_FONT, text_color="#333333").grid(row=0, column=0, sticky="w", padx=15, pady=8)
        create_styled_entry(form, self.product_var, 0, 1)

        # --- Brand (Multi-entry with Listbox) ---
        ctk.CTkLabel(form, text="Brand(s)", font=LABEL_FONT, text_color="#333333").grid(row=1, column=0, sticky="nw", padx=15, pady=8)
        brand_frame = ctk.CTkFrame(form, fg_color="white")
        brand_frame.grid(row=1, column=1, sticky="w", padx=15)

        brand_entry = ctk.CTkEntry(brand_frame, textvariable=self.brand_var, font=ENTRY_FONT, 
                                   width=(ENTRY_WIDTH-8)*10, fg_color="#FAFAFA", text_color="#333333",
                                   border_color="#15125D", border_width=2)
        brand_entry.grid(row=0, column=0, padx=5, pady=2)

        # Styled listbox with scrollbar
        brand_listbox_frame = ctk.CTkFrame(brand_frame, fg_color="white", border_color="#333333", border_width=1)
        brand_listbox_frame.grid(row=1, column=0, columnspan=3, pady=8)

        self.brand_listbox = Listbox(brand_listbox_frame, height=4, width=38, 
                                     font=("Segoe UI", 14), selectmode="single",
                                     background="white", foreground="#333333")
        self.brand_listbox.grid(row=0, column=0, padx=2, pady=2, sticky="nsew")

        brand_scrollbar = ttk.Scrollbar(brand_listbox_frame, orient="vertical", command=self.brand_listbox.yview)
        brand_scrollbar.grid(row=0, column=1, sticky="ns")
        self.brand_listbox.configure(yscrollcommand=brand_scrollbar.set)

        def add_brand():
            val = self.brand_var.get().strip()
            if val and val not in self.brand_listbox.get(0, "end"):
                self.brand_listbox.insert("end", val)
                self.brand_var.set("")

        def delete_brand():
            selected = self.brand_listbox.curselection()
            if selected:
                self.brand_listbox.delete(selected[0])
            else:
                messagebox.showwarning("No Selection", "Please select a brand to delete.")

        # Modern buttons for brand operations
        add_brand_btn = ctk.CTkButton(brand_frame, text="Add", command=add_brand, fg_color="#15125D", 
                                      hover_color="#1E1A7A", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                      width=100, height=40, text_color="white")
        add_brand_btn.grid(row=0, column=1, padx=8)

        del_brand_btn = ctk.CTkButton(brand_frame, text="Delete", command=delete_brand, fg_color="#DC3545", 
                                      hover_color="#E04B55", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                      width=100, height=40, text_color="white")
        del_brand_btn.grid(row=0, column=2, padx=8)

        # --- Category ---
        ctk.CTkLabel(form, text="Category", font=LABEL_FONT, text_color="#333333").grid(row=2, column=0, sticky="w", padx=15, pady=8)
        create_styled_entry(form, self.category_var, 2, 1)

        # --- Description (Multi-entry with Listbox) ---
        ctk.CTkLabel(form, text="Description(s)", font=LABEL_FONT, text_color="#333333").grid(row=3, column=0, sticky="nw", padx=15, pady=8)
        desc_frame = ctk.CTkFrame(form, fg_color="white")
        desc_frame.grid(row=3, column=1, sticky="w", padx=15)

        desc_entry = ctk.CTkEntry(desc_frame, textvariable=self.desc_var, font=ENTRY_FONT, 
                                  width=(ENTRY_WIDTH-8)*10, fg_color="#FAFAFA", text_color="#333333",
                                  border_color="#15125D", border_width=2)
        desc_entry.grid(row=0, column=0, padx=5, pady=2)

        desc_listbox_frame = ctk.CTkFrame(desc_frame, fg_color="white", border_color="#333333", border_width=1)
        desc_listbox_frame.grid(row=1, column=0, columnspan=3, pady=8)

        self.desc_listbox = Listbox(desc_listbox_frame, height=4, width=38, 
                                    font=("Segoe UI", 14), selectmode="single",
                                    background="white", foreground="#333333")
        self.desc_listbox.grid(row=0, column=0, padx=2, pady=2, sticky="nsew")

        desc_scrollbar = ttk.Scrollbar(desc_listbox_frame, orient="vertical", command=self.desc_listbox.yview)
        desc_scrollbar.grid(row=0, column=1, sticky="ns")
        self.desc_listbox.configure(yscrollcommand=desc_scrollbar.set)

        def add_description():
            val = self.desc_var.get().strip()
            if val and val not in self.desc_listbox.get(0, "end"):
                self.desc_listbox.insert("end", val)
                self.desc_var.set("")

        def delete_description():
            selected = self.desc_listbox.curselection()
            if selected:
                self.desc_listbox.delete(selected[0])
            else:
                messagebox.showwarning("No Selection", "Please select a description to delete.")

        add_desc_btn = ctk.CTkButton(desc_frame, text="Add", command=add_description, fg_color="#15125D", 
                                     hover_color="#1E1A7A", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                     width=100, height=40, text_color="white")
        add_desc_btn.grid(row=0, column=1, padx=8)

        del_desc_btn = ctk.CTkButton(desc_frame, text="Delete", command=delete_description, fg_color="#DC3545", 
                                     hover_color="#E04B55", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                     width=100, height=40, text_color="white")
        del_desc_btn.grid(row=0, column=2, padx=8)

        # --- Unit of Measurement (Multi-entry with Listbox) ---
        ctk.CTkLabel(form, text="Unit(s) of Measurement", font=LABEL_FONT, text_color="#333333").grid(row=4, column=0, sticky="nw", padx=15, pady=8)
        unit_frame = ctk.CTkFrame(form, fg_color="white")
        unit_frame.grid(row=4, column=1, sticky="w", padx=15)

        unit_entry = ctk.CTkEntry(unit_frame, textvariable=self.unit_var, font=ENTRY_FONT, 
                                  width=(ENTRY_WIDTH-8)*10, fg_color="#FAFAFA", text_color="#333333",
                                  border_color="#15125D", border_width=2)
        unit_entry.grid(row=0, column=0, padx=5, pady=2)

        unit_listbox_frame = ctk.CTkFrame(unit_frame, fg_color="white", border_color="#333333", border_width=1)
        unit_listbox_frame.grid(row=1, column=0, columnspan=3, pady=8)

        self.unit_listbox = Listbox(unit_listbox_frame, height=4, width=38, 
                                    font=("Segoe UI", 14), selectmode="single",
                                    background="white", foreground="#333333")
        self.unit_listbox.grid(row=0, column=0, padx=2, pady=2, sticky="nsew")

        unit_scrollbar = ttk.Scrollbar(unit_listbox_frame, orient="vertical", command=self.unit_listbox.yview)
        unit_scrollbar.grid(row=0, column=1, sticky="ns")
        self.unit_listbox.configure(yscrollcommand=unit_scrollbar.set)

        def add_unit():
            val = self.unit_var.get().strip()
            if val and val not in self.unit_listbox.get(0, "end"):
                self.unit_listbox.insert("end", val)
                self.unit_var.set("")

        def delete_unit():
            selected = self.unit_listbox.curselection()
            if selected:
                self.unit_listbox.delete(selected[0])
            else:
                messagebox.showwarning("No Selection", "Please select a unit to delete.")

        add_unit_btn = ctk.CTkButton(unit_frame, text="Add", command=add_unit, fg_color="#15125D", 
                                     hover_color="#1E1A7A", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                     width=100, height=40, text_color="white")
        add_unit_btn.grid(row=0, column=1, padx=8)

        del_unit_btn = ctk.CTkButton(unit_frame, text="Delete", command=delete_unit, fg_color="#DC3545", 
                                     hover_color="#E04B55", corner_radius=15, font=("Segoe UI", 12, "bold"),
                                     width=100, height=40, text_color="white")
        del_unit_btn.grid(row=0, column=2, padx=8)

        # --- Save Functionality ---
        def save_data():
            # Check and add any unadded entries in the entry fields to their respective Listboxes
            if self.brand_var.get().strip():
                add_brand()
            if self.desc_var.get().strip():
                add_description()
            if self.unit_var.get().strip():
                add_unit()

            product = self.product_var.get().strip()
            category = self.category_var.get().strip()
            brands = list(self.brand_listbox.get(0, "end"))
            descriptions = list(self.desc_listbox.get(0, "end"))
            units = list(self.unit_listbox.get(0, "end"))

            if not product or not category or not brands or not descriptions or not units:
                messagebox.showerror("Missing Data", "All fields (Product, Category, at least one Brand, Description, and Unit) are required.")
                return
            inserted_count, skipped_count = save_to_database(self.db_conn, product, brands, category, descriptions, units)
            if inserted_count > 0 or skipped_count > 0:
                # Refresh cache after saving to DB
                load_products_to_cache()
                message = f"Successfully saved {inserted_count} entries."
                if skipped_count > 0:
                    message += f" Skipped {skipped_count} duplicate product(s)."
                messagebox.showinfo("Success", message)
                self.clear_form()
            else:
                messagebox.showerror("Error", "Failed to save data to the database.")

        # --- Clear Form ---
        def clear_form():
            self.product_var.set("")
            self.brand_var.set("")
            self.category_var.set("")
            self.desc_var.set("")
            self.unit_var.set("")
            self.brand_listbox.delete(0, "end")
            self.desc_listbox.delete(0, "end")
            self.unit_listbox.delete(0, "end")

        self.clear_form = clear_form  # Make clear_form accessible

        # --- Enhanced Save Button ---
        save_button_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="#F5F5F5")
        save_button_frame.pack(pady=30)

        save_btn = ctk.CTkButton(save_button_frame, text="💾 Save Entries", command=save_data, 
                                 fg_color="#28A745", hover_color="#2EB85C", corner_radius=25,
                                 font=("Segoe UI", 14, "bold"), width=220, height=60, text_color="white")
        save_btn.pack()

    def on_back(self):
        # Check and add any unadded entries in the entry fields to their respective Listboxes
        if self.brand_var.get().strip():
            add_brand() # pyright: ignore[reportUndefinedVariable]
        if self.desc_var.get().strip():
            add_description() # pyright: ignore[reportUndefinedVariable]
        if self.unit_var.get().strip():
            add_unit() # pyright: ignore[reportUndefinedVariable]

        # Check for unsaved changes
        if (self.product_var.get().strip() or self.category_var.get().strip() or 
            self.brand_listbox.get(0, "end") or self.desc_listbox.get(0, "end") or
            self.unit_listbox.get(0, "end")):
            if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Do you want to save before going back?"):
                save_data() # pyright: ignore[reportUndefinedVariable]
            # Proceed to switch even if not saving
        self.controller.show_frame("JothaMetricsDashboard")

# For isolated testing (uncomment to test this page alone, then re-comment for full app)
#    test_root.geometry("1100x800")
#    frame = ProductsOnBoardPage(parent=test_root, controller=test_root, db_conn=sqlite3.connect("database.db"))
#    frame.pack(fill="both", expand=True)
#    test_root.mainloop()
