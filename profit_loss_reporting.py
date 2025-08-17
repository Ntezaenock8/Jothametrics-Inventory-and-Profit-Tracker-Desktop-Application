import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, font, messagebox
import sqlite3
from datetime import datetime

import locale
# ...existing imports...
# Set locale for currency formatting
try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:
    pass


class ProfitLossReporting(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn
        
        # Initialize variables
        self.period_var = tk.StringVar(value="Monthly")
        self.year_var = tk.StringVar(value="2025")
        self.period_detail_var = tk.StringVar(value="January")
        self.all_periods_var = tk.BooleanVar(value=False)
        self.gross_summary_var = tk.StringVar(value="")
        self.net_summary_var = tk.StringVar(value="")
        self.stock_valuation_var = tk.StringVar(value="Current Stock Valuation: UGX 0.00")
        
        # Define fonts
        self.custom_font = font.Font(family="Segoe UI", size=13)
        self.summary_font = font.Font(family="TkDefaultFont", size=16, weight="bold")
        
        self.setup_ui()
        
        # Initial report generation
        self.generate_report()
    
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
            text="PROFIT/LOSS REPORTING", 
            font=("Arial", 20, "bold"), 
            text_color="white"
        )
        main_heading.pack(side="left", expand=True)

        # --- Period Selector Frame ---
        selector_frame = tk.Frame(self)
        selector_frame.pack(fill="x", padx=10, pady=10)

        # Period Type
        tk.Label(selector_frame, text="Report Type:", font=self.custom_font).pack(side="left", padx=5)
        self.period_combo = ttk.Combobox(selector_frame, textvariable=self.period_var, 
                                       font=self.custom_font, width=15, state="readonly")
        self.period_combo['values'] = ("Monthly", "Quarterly", "Annual")
        self.period_combo.pack(side="left", padx=5)

        # Year
        tk.Label(selector_frame, text="Year:", font=self.custom_font).pack(side="left", padx=5)
        self.year_combo = ttk.Combobox(selector_frame, textvariable=self.year_var, 
                                     font=self.custom_font, width=10, state="readonly")
        self.year_combo['values'] = ("2024", "2025")
        self.year_combo.pack(side="left", padx=5)

        # Month or Quarter
        self.period_detail_label = tk.Label(selector_frame, text="Month:", font=self.custom_font)
        self.period_detail_label.pack(side="left", padx=5)
        self.period_detail_combo = ttk.Combobox(selector_frame, textvariable=self.period_detail_var, 
                                              font=self.custom_font, width=15, state="readonly")
        self.period_detail_combo['values'] = ("January", "February", "March", "April", "May", "June", 
                                            "July", "August", "September", "October", "November", "December")
        self.period_detail_combo.pack(side="left", padx=5)

        # All Periods Checkbox
        self.all_periods_check = tk.Checkbutton(selector_frame, text="Show All Periods", 
                                              variable=self.all_periods_var, font=self.custom_font)
        self.all_periods_check.pack(side="left", padx=5)

        # Bind period type change
        self.period_var.trace_add("write", self.update_period_detail)

        # --- Generate Report Button ---
        generate_btn_frame = tk.Frame(self)
        generate_btn_frame.pack(fill="x", pady=5)
        ctk.CTkButton(
            generate_btn_frame, 
            text="Generate Report", 
            font=("Segoe UI", 14, "bold"), 
            command=self.generate_report, 
            fg_color="#074E18", 
            hover_color="#09B141", 
            width=120, 
            height=40, 
            text_color="white"
        ).pack()

        # --- Results Frame (Labels for Single Period) ---
        self.results_frame = tk.Frame(self)
        self.results_frame.pack(fill="x", padx=10, pady=10)
        self.results_frame.pack_forget()  # Hidden by default

        self.title_label = tk.Label(self.results_frame, text="Short Income Statement", font=self.summary_font)
        self.title_label.pack(fill="x", padx=5, pady=5)
        
        self.no_data_label = tk.Label(self.results_frame, text="Select a period to view results.", 
                                    font=self.summary_font, fg="green")
        self.no_data_label.pack(fill="x", padx=5, pady=10)
        self.no_data_label.pack_forget()  # Hidden by default
        
        self.period_label = tk.Label(self.results_frame, text="Period: ", font=self.summary_font, anchor="w")
        self.period_label.pack(fill="x", padx=5, pady=2)
        
        self.revenue_label = tk.Label(self.results_frame, text="Revenue: UGX ", font=self.summary_font, anchor="w")
        self.revenue_label.pack(fill="x", padx=5, pady=2)
        
        self.cost_label = tk.Label(self.results_frame, text="Cost: UGX ", font=self.summary_font, anchor="w")
        self.cost_label.pack(fill="x", padx=5, pady=2)
        
        self.gross_profit_label = tk.Label(self.results_frame, text="Gross Profit/Loss: UGX ", 
                                         font=self.summary_font, anchor="w")
        self.gross_profit_label.pack(fill="x", padx=5, pady=2)
        
        self.expenses_label = tk.Label(self.results_frame, text="Expenses: UGX ", font=self.summary_font, anchor="w")
        self.expenses_label.pack(fill="x", padx=5, pady=2)
        
        self.net_profit_label = tk.Label(self.results_frame, text="Net Profit/Loss: UGX ", 
                                       font=self.summary_font, anchor="w")
        self.net_profit_label.pack(fill="x", padx=5, pady=2)

        # --- Treeview for Multi-Period Results ---
        self.tree_frame = tk.Frame(self)
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree_frame.pack_forget()  # Hidden by default

        columns = ("period", "revenue", "cost", "gross_profit", "expenses", "net_profit")
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=self.custom_font)
        style.configure("Treeview.Heading", font=self.custom_font)

        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", style="Treeview", height=5)
        self.tree.heading("period", text="Period")
        self.tree.heading("revenue", text="Revenue (UGX)")
        self.tree.heading("cost", text="Cost (UGX)")
        self.tree.heading("gross_profit", text="Gross Profit/Loss (UGX)")
        self.tree.heading("expenses", text="Expenses (UGX)")
        self.tree.heading("net_profit", text="Net Profit/Loss (UGX)")
        
        for col in columns:
            self.tree.column(col, width=150)

        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")
        
        self.title_label_tree = tk.Label(self.tree_frame, text="Short Income Statement", font=self.custom_font)
        self.title_label_tree.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=5)
        
        self.no_records_label = tk.Label(self.tree_frame, text="Select a period to view results.", 
                                       font=self.custom_font, fg="green")
        self.no_records_label.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=10)
        self.no_records_label.grid_remove()
        
        self.tree_frame.grid_rowconfigure(1, weight=1)
        self.tree_frame.grid_columnconfigure(0, weight=1)

        # Configure Treeview tags
        self.tree.tag_configure("profit", foreground="green")
        self.tree.tag_configure("loss", foreground="red")

        # --- Summary Frame ---
        summary_frame = tk.Frame(self)
        summary_frame.pack(fill="x", padx=10, pady=5)
        
        self.gross_summary_label = tk.Label(summary_frame, textvariable=self.gross_summary_var, 
                                          font=self.custom_font, anchor="w")
        self.gross_summary_label.pack(fill="x", padx=5, pady=2)
        
        self.net_summary_label = tk.Label(summary_frame, textvariable=self.net_summary_var, 
                                        font=self.custom_font, anchor="w")
        self.net_summary_label.pack(fill="x", padx=5, pady=2)
        
        self.stock_valuation_label = tk.Label(summary_frame, textvariable=self.stock_valuation_var, 
                                            font=self.custom_font, anchor="w")
        self.stock_valuation_label.pack(fill="x", padx=5, pady=2)

        # --- Refresh Button ---
        refresh_btn_frame = tk.Frame(self)
        refresh_btn_frame.pack(fill="x", pady=5)
        ctk.CTkButton(
            refresh_btn_frame, 
            text="Refresh", 
            font=("Segoe UI", 14, "bold"), 
            command=self.generate_report, 
            fg_color="#074E18", 
            hover_color="#09B141", 
            width=120, 
            height=40, 
            text_color="white"
        ).pack()

    def go_back(self):
        """Clear all session/report data and navigate back to dashboard."""
        # Reset all variables
        self.period_var.set("Monthly")
        self.year_var.set("2025")
        self.period_detail_var.set("January")
        self.all_periods_var.set(False)
        self.gross_summary_var.set("")
        self.net_summary_var.set("")
        self.stock_valuation_var.set("Current Stock Valuation: UGX 0.00")

        # Clear preview table if it exists
        if hasattr(self, "tree"):
            for row in self.tree.get_children():
                self.tree.delete(row)
        if hasattr(self, "results_frame"):
            self.results_frame.pack_forget()
        if hasattr(self, "no_data_label"):
            self.no_data_label.pack_forget()
        if hasattr(self, "no_records_label"):
            self.no_records_label.grid_remove()

        # Navigate back to dashboard
        self.controller.show_frame("JothaMetricsDashboard")

    def update_period_detail(self, *args):
        """Update period detail options based on selected period type"""
        period_type = self.period_var.get()
        if period_type == "Monthly":
            self.period_detail_label.config(text="Month:")
            self.period_detail_combo['values'] = ("January", "February", "March", "April", "May", "June", 
                                                "July", "August", "September", "October", "November", "December")
            self.period_detail_var.set("January")
            self.all_periods_check.config(state="normal")
        elif period_type == "Quarterly":
            self.period_detail_label.config(text="Quarter:")
            self.period_detail_combo['values'] = ("Q1", "Q2", "Q3", "Q4")
            self.period_detail_var.set("Q1")
            self.all_periods_check.config(state="normal")
        else:  # Annual
            self.period_detail_label.config(text="")
            self.period_detail_combo['values'] = ()
            self.period_detail_var.set("")
            self.all_periods_check.config(state="normal")

    def calculate_current_stock_valuation(self):
        """
        Calculate current stock valuation using FIFO logic.
        For each product, match remaining inventory with the most recent purchase batches
        since FIFO means older batches are sold first.
        """
        if not self.db_conn:
            return 0.0
            
        cursor = self.db_conn.cursor()
        
        try:
            total_valuation = 0.0
            
            # Get all products with current inventory > 0
            cursor.execute("""
                SELECT i.product_id, i.quantity as current_inventory
                FROM inventory i
                WHERE i.quantity > 0
            """)
            inventory_items = cursor.fetchall()
            
            for product_id, current_inventory in inventory_items:
                # Get all inventory batches for this product ordered by purchase date (newest first for FIFO)
                # Since FIFO means oldest sold first, remaining inventory comes from newest batches
                cursor.execute("""
                    SELECT batch_id, buying_price, quantity, purchase_date
                    FROM inventory_batches 
                    WHERE product_id = ? AND quantity > 0
                    ORDER BY purchase_date DESC, batch_id DESC
                """, (product_id,))
                batches = cursor.fetchall()
                
                remaining_to_value = current_inventory
                product_valuation = 0.0
                
                # Allocate remaining inventory to batches starting from newest (FIFO logic)
                for batch_id, buying_price, batch_quantity, purchase_date in batches:
                    if remaining_to_value <= 0:
                        break
                    
                    # Take the minimum of what's needed and what's available in this batch
                    quantity_from_batch = min(remaining_to_value, batch_quantity)
                    batch_value = quantity_from_batch * buying_price
                    product_valuation += batch_value
                    remaining_to_value -= quantity_from_batch
                
                total_valuation += product_valuation
            
            return total_valuation
            
        except sqlite3.Error as e:
            print(f"Error calculating stock valuation: {e}")
            return 0.0

    def get_profit_data(self, period_type, selected_year, selected_period=None, show_all=False):
        """Improved profit/loss data calculation with corrected FIFO stock valuation."""
        if not self.db_conn:
            return ("Database connection not available", 0.0)
            
        cursor = self.db_conn.cursor()
        result = []
        
        try:
            # Calculate stock valuation using FIFO logic
            stock_valuation = self.calculate_current_stock_valuation()

            # Period processing
            month_map = {
                "January": "01", "February": "02", "March": "03", "April": "04",
                "May": "05", "June": "06", "July": "07", "August": "08",
                "September": "09", "October": "10", "November": "11", "December": "12"
            }
            
            if period_type == "Monthly":
                if show_all:
                    periods = [(month, month_map[month]) for month in month_map]
                else:
                    periods = [(selected_period, month_map.get(selected_period, "01"))]
            elif period_type == "Quarterly":
                if show_all:
                    periods = [("Q1", ["01", "02", "03"]), ("Q2", ["04", "05", "06"]), 
                               ("Q3", ["07", "08", "09"]), ("Q4", ["10", "11", "12"])]
                else:
                    quarter_months = {
                        "Q1": ["01", "02", "03"], "Q2": ["04", "05", "06"], 
                        "Q3": ["07", "08", "09"], "Q4": ["10", "11", "12"]
                    }
                    periods = [(selected_period, quarter_months.get(selected_period, ["01", "02", "03"]))]
            else:  # Annual
                periods = [(selected_year, None)]

            for period_name, period_filter in periods:
                # Revenue calculation
                revenue_query = """
                    SELECT SUM(selling_price * quantity_sold) 
                    FROM sales 
                    WHERE strftime('%Y', sale_date) = ?
                """
                revenue_params = [selected_year]
                
                if period_type == "Monthly" and period_filter:
                    revenue_query += " AND strftime('%m', sale_date) = ?"
                    revenue_params.append(period_filter)
                elif period_type == "Quarterly" and period_filter:
                    revenue_query += " AND strftime('%m', sale_date) IN (?, ?, ?)"
                    revenue_params.extend(period_filter)
                    
                cursor.execute(revenue_query, revenue_params)
                revenue = cursor.fetchone()[0] or 0.0

                # Cost calculation using sale_batches
                cost_query_primary = """
                    SELECT SUM(sb.quantity_used * sb.buying_price)
                    FROM sale_batches sb
                    JOIN sales s ON sb.sale_id = s.sale_id
                    WHERE strftime('%Y', s.sale_date) = ?
                """
                cost_params = [selected_year]
                
                if period_type == "Monthly" and period_filter:
                    cost_query_primary += " AND strftime('%m', s.sale_date) = ?"
                    cost_params.append(period_filter)
                elif period_type == "Quarterly" and period_filter:
                    cost_query_primary += " AND strftime('%m', s.sale_date) IN (?, ?, ?)"
                    cost_params.extend(period_filter)
                    
                cursor.execute(cost_query_primary, cost_params)
                cost = cursor.fetchone()[0] or 0.0
                
                # Fallback method if sale_batches data is incomplete
                if cost == 0.0 and revenue > 0.0:
                    # Use weighted average cost for sold items
                    cost_query_fallback = """
                        SELECT SUM(s.quantity_sold * avg_cost.avg_buying_price)
                        FROM sales s
                        JOIN (
                            SELECT product_id, AVG(buying_price) as avg_buying_price
                            FROM inventory_batches
                            GROUP BY product_id
                        ) avg_cost ON s.product_id = avg_cost.product_id
                        WHERE strftime('%Y', s.sale_date) = ?
                    """
                    cursor.execute(cost_query_fallback, cost_params)
                    cost_fallback = cursor.fetchone()[0] or 0.0
                    cost = cost_fallback

                # Expenses calculation
                expense_query = "SELECT SUM(amount) FROM expenses WHERE strftime('%Y', expense_date) = ?"
                expense_params = [selected_year]
                
                if period_type == "Monthly" and period_filter:
                    expense_query += " AND strftime('%m', expense_date) = ?"
                    expense_params.append(period_filter)
                elif period_type == "Quarterly" and period_filter:
                    expense_query += " AND strftime('%m', expense_date) IN (?, ?, ?)"
                    expense_params.extend(period_filter)
                    
                cursor.execute(expense_query, expense_params)
                expenses = cursor.fetchone()[0] or 0.0

                # Calculate profits
                gross_profit = revenue - cost
                net_profit = gross_profit - expenses

                if revenue > 0 or cost > 0 or expenses > 0:
                    if period_type == "Annual":
                        period_label = selected_year
                    else:
                        period_label = f"{period_name} {selected_year}"
                    result.append((period_label, revenue, cost, gross_profit, expenses, net_profit))

            if not result:
                return ("No Records Exist", stock_valuation)
            return (result, stock_valuation)
        
        except sqlite3.Error as e:
            print(f"Database error in get_profit_data: {e}")
            return ("Database error occurred", 0.0)


    def generate_report(self):
        """Populate labels or Treeview with profit/loss data from database."""
        # Clear existing data
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        period_type = self.period_var.get()
        year = self.year_var.get()
        period_detail = self.period_detail_var.get() if period_type != "Annual" else None
        show_all = self.all_periods_var.get()
        
        data, stock_valuation = self.get_profit_data(period_type, year, period_detail, show_all)
        
        # Format stock valuation
        try:
            formatted_stock_valuation = locale.format_string("%.2f", stock_valuation, grouping=True)
        except Exception:
            formatted_stock_valuation = f"{stock_valuation:.2f}"
        self.stock_valuation_var.set(f"Current Stock Valuation: UGX {formatted_stock_valuation}")
        
        if isinstance(data, str):  # Error or no data
            self.tree_frame.pack_forget()
            self.results_frame.pack(fill="x", padx=10, pady=10)
            self.no_data_label.config(text="No Records Exist", fg="red")
            self.no_data_label.pack(fill="x", padx=5, pady=10)
            self.period_label.pack_forget()
            self.revenue_label.pack_forget()
            self.cost_label.pack_forget()
            self.gross_profit_label.pack_forget()
            self.expenses_label.pack_forget()
            self.net_profit_label.pack_forget()
            self.no_records_label.config(text="No Records Exist", fg="red")
            self.no_records_label.grid_remove()
            self.gross_summary_var.set("")
            self.net_summary_var.set("")
            return
        
        self.no_data_label.pack_forget()
        self.no_records_label.grid_remove()
        
        if show_all:  # Show Treeview for all periods
            self.results_frame.pack_forget()
            self.tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
            for row in data:
                # Format all currency fields
                formatted_revenue = locale.format_string("%.2f", row[1], grouping=True)
                formatted_cost = locale.format_string("%.2f", row[2], grouping=True)
                formatted_gross = locale.format_string("%.2f", row[3], grouping=True)
                formatted_expenses = locale.format_string("%.2f", row[4], grouping=True)
                formatted_net = locale.format_string("%.2f", row[5], grouping=True)
                tag = "profit" if row[3] >= 0 else "loss"
                self.tree.insert(
                    "", "end",
                    values=(
                        row[0],
                        f"UGX {formatted_revenue}",
                        f"UGX {formatted_cost}",
                        f"UGX {formatted_gross}",
                        f"UGX {formatted_expenses}",
                        f"UGX {formatted_net}"
                    ),
                    tags=(tag,)
                )
            total_gross = sum(row[3] for row in data)
            total_net = sum(row[5] for row in data)
            period_text = f"{year}" if period_type == "Annual" else f"{period_type} Periods in {year}"
            formatted_total_gross = locale.format_string("%.2f", abs(total_gross), grouping=True)
            formatted_total_net = locale.format_string("%.2f", abs(total_net), grouping=True)
            self.gross_summary_var.set(
                f"Gross {'Profit' if total_gross >= 0 else 'Loss'} for {period_text}: UGX {formatted_total_gross}"
            )
            self.net_summary_var.set(
                f"Net {'Profit' if total_net >= 0 else 'Loss'} for {period_text}: UGX {formatted_total_net}"
            )
        else:  # Show labels for single period
            self.tree_frame.pack_forget()
            self.results_frame.pack(fill="x", padx=10, pady=10)
            self.period_label.pack(fill="x", padx=5, pady=2)
            self.revenue_label.pack(fill="x", padx=5, pady=2)
            self.cost_label.pack(fill="x", padx=5, pady=2)
            self.gross_profit_label.pack(fill="x", padx=5, pady=2)
            self.expenses_label.pack(fill="x", padx=5, pady=2)
            self.net_profit_label.pack(fill="x", padx=5, pady=2)
            row = data[0]
            formatted_revenue = locale.format_string("%.2f", row[1], grouping=True)
            formatted_cost = locale.format_string("%.2f", row[2], grouping=True)
            formatted_gross = locale.format_string("%.2f", row[3], grouping=True)
            formatted_expenses = locale.format_string("%.2f", row[4], grouping=True)
            formatted_net = locale.format_string("%.2f", row[5], grouping=True)
            self.period_label.config(text=f"Period: {row[0]}")
            self.revenue_label.config(text=f"Revenue: UGX {formatted_revenue}")
            self.cost_label.config(text=f"Cost: UGX {formatted_cost}")
            self.gross_profit_label.config(
                text=f"Gross {'Profit' if row[3] >= 0 else 'Loss'}: UGX {formatted_gross}",
                fg="green" if row[3] >= 0 else "red"
            )
            self.expenses_label.config(text=f"Expenses: UGX {formatted_expenses}")
            self.net_profit_label.config(
                text=f"Net {'Profit' if row[5] >= 0 else 'Loss'}: UGX {formatted_net}",
                fg="green" if row[5] >= 0 else "red"
            )
            self.gross_summary_var.set("")
            self.net_summary_var.set("")


    def refresh_data(self):
        """Refresh data when frame is shown"""
        self.generate_report()

    def test_stock_valuation(self):
        """Test function to verify the stock valuation calculation"""
        if not self.db_conn:
            return 0.0
            
        cursor = self.db_conn.cursor()
        
        try:
            # Show current inventory
            cursor.execute("""
                SELECT i.product_id, p.product_name, i.quantity
                FROM inventory i
                JOIN products p ON i.product_id = p.product_id
                WHERE i.quantity > 0
                ORDER BY i.product_id
            """)
            inventory_items = cursor.fetchall()
            
            for product_id, product_name, quantity in inventory_items:
                # Show batches for this product
                cursor.execute("""
                    SELECT batch_id, buying_price, quantity, purchase_date
                    FROM inventory_batches 
                    WHERE product_id = ? AND quantity > 0
                    ORDER BY purchase_date DESC, batch_id DESC
                """, (product_id,))
                batches = cursor.fetchall()
            
            # Calculate and show valuation
            valuation = self.calculate_current_stock_valuation()
            return valuation
            
        except sqlite3.Error as e:
            print(f"Error in test_stock_valuation: {e}")
            return 0.0

    def validate_data_integrity(self):
        """Check data integrity for profit calculations"""
        if not self.db_conn:
            return False
            
        cursor = self.db_conn.cursor()
        
        try:
            # Check if all sales have corresponding sale_batches
            cursor.execute("""
                SELECT s.sale_id, s.product_id, s.quantity_sold
                FROM sales s
                LEFT JOIN sale_batches sb ON s.sale_id = sb.sale_id
                WHERE sb.sale_id IS NULL
            """)
            missing_batches = cursor.fetchall()
            
            if missing_batches:
                print(f"Warning: {len(missing_batches)} sales without batch tracking found")
                for sale in missing_batches:
                    print(f"Sale ID: {sale[0]}, Product ID: {sale[1]}, Quantity: {sale[2]}")
            
            # Check inventory vs batch quantities
            cursor.execute("""
                SELECT i.product_id, i.quantity as inventory_qty, 
                       COALESCE(SUM(ib.quantity), 0) as batch_total
                FROM inventory i
                LEFT JOIN inventory_batches ib ON i.product_id = ib.product_id
                GROUP BY i.product_id, i.quantity
                HAVING inventory_qty != batch_total
            """)
            quantity_mismatches = cursor.fetchall()
            
            if quantity_mismatches:
                print(f"Warning: {len(quantity_mismatches)} inventory quantity mismatches found")
                
            return len(missing_batches) == 0 and len(quantity_mismatches) == 0
            
        except sqlite3.Error as e:
            print(f"Validation Error: {e}")
            return False