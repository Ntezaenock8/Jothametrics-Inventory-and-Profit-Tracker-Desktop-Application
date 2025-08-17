import customtkinter as ctk
import sqlite3
import os
import sys
from jothametrics_dashboard import JothaMetricsDashboard
from products_on_board_page import ProductsOnBoardPage
from products_manager_view import ProductsManagerView
from restocking_module import RestockingModule
from current_inventory_view import CurrentInventoryView
from restocking_history_view import RestockingHistoryView
from sales_recording_module import SalesRecordingModule
from sales_history import SalesHistory
from expense_recording import ExpenseRecording  # Import the refactored expense module
from expenses_history import ExpensesHistory  # Import the refactored expenses history module
from profit_loss_reporting import ProfitLossReporting  # Import the refactored profit loss reporting module
import database_setup
import data_cache

def get_db_path(db_name="database.db"):
    """Get the correct database path whether running as script or executable"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(__file__)
    return os.path.join(base_path, db_name)

class MainApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("Inventory and Profits Tracker")
        self.geometry("800x600")
        
        # Make window resizable
        self.resizable(True, True)
        
        # Set minimum window size
        self.minsize(800, 600)

        # Database setup
        try:
            database_setup.create_tables()
            print("Database setup completed.")
        except Exception as e:
            print(f"Error setting up database: {e}")

        # Create database connection
        try:
            self.db_conn = sqlite3.connect(get_db_path(), timeout=10)
            self.db_conn.execute("PRAGMA foreign_keys = ON;")
            print("Database connection established.")
        except sqlite3.Error as e:
            print(f"Error connecting to database: {e}")
            self.db_conn = None

        # Load product cache
        try:
            data_cache.load_products_to_cache()
            print("Product cache loaded.")
        except Exception as e:
            print(f"Error loading product cache: {e}")

        # Container for frames
        container = ctk.CTkFrame(self)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Dictionary of frames
        self.frames = {}
        
        # List of page classes to initialize
        page_classes = [
            JothaMetricsDashboard,
            ProductsOnBoardPage,
            ProductsManagerView,
            RestockingModule,
            CurrentInventoryView,
            RestockingHistoryView,
            SalesRecordingModule,
            SalesHistory,
            ExpenseRecording,  # Add the refactored expense recording module
            ExpensesHistory,   # Add the refactored expenses history module
            ProfitLossReporting,  # Add the refactored profit loss reporting module
        ]
        
        # Initialize all frames
        for PageClass in page_classes:
            page_name = PageClass.__name__
            try:
                frame = PageClass(parent=container, controller=self, db_conn=self.db_conn)
                self.frames[page_name] = frame
                frame.grid(row=0, column=0, sticky="nsew")
                print(f"Successfully initialized {page_name}")
            except Exception as e:
                print(f"Error initializing {page_name}: {e}")

        # Start on Dashboard
        self.show_frame("JothaMetricsDashboard")

    def show_frame(self, page_name):
        """Show the specified frame"""
        frame = self.frames.get(page_name)
        if frame:
            # Refresh product cache before showing any frame to ensure latest data
            try:
                data_cache.load_products_to_cache()
                print(f"Product cache refreshed before showing {page_name}")
            except Exception as e:
                print(f"Error refreshing product cache: {e}")
            
            frame.tkraise()
            print(f"Showing frame: {page_name}")
            
            # Refresh frame data if it has a refresh method
            if hasattr(frame, 'refresh_data'):
                try:
                    frame.refresh_data()
                    print(f"Data refreshed for {page_name}")
                except Exception as e:
                    print(f"Error refreshing data for {page_name}: {e}")
            
            # Special handling for frames that use product comboboxes
            if hasattr(frame, 'refresh_products'):
                try:
                    frame.refresh_products()
                    print(f"Products refreshed for {page_name}")
                except Exception as e:
                    print(f"Error refreshing products for {page_name}: {e}")
                    
        else:
            print(f"Error: Page {page_name} not found in frames")
            print(f"Available frames: {list(self.frames.keys())}")

    def get_db_connection(self):
        """Get database connection (for backward compatibility)"""
        return self.db_conn

    def refresh_product_cache(self):
        """Refresh product cache and update all frames that use products"""
        try:
            data_cache.load_products_to_cache()
            print("Product cache refreshed.")
            
            # Refresh frames that use product data
            frames_to_refresh = ['RestockingModule', 'SalesRecordingModule', 'ProductsManagerView']
            for frame_name in frames_to_refresh:
                frame = self.frames.get(frame_name)
                if frame:
                    if hasattr(frame, 'refresh_products'):
                        frame.refresh_products()
                    if hasattr(frame, 'refresh_data'):
                        frame.refresh_data()
                    
        except Exception as e:
            print(f"Error refreshing product cache: {e}")

    def refresh_all_frames(self):
        """Refresh all frames data - useful after major database changes"""
        print("Refreshing all frames...")
        try:
            # First refresh the product cache
            data_cache.load_products_to_cache()
            
            # Then refresh all frames
            for frame_name, frame in self.frames.items():
                if hasattr(frame, 'refresh_data'):
                    try:
                        frame.refresh_data()
                        print(f"Refreshed data for {frame_name}")
                    except Exception as e:
                        print(f"Error refreshing data for {frame_name}: {e}")
                        
                if hasattr(frame, 'refresh_products'):
                    try:
                        frame.refresh_products()
                        print(f"Refreshed products for {frame_name}")
                    except Exception as e:
                        print(f"Error refreshing products for {frame_name}: {e}")
                        
        except Exception as e:
            print(f"Error in refresh_all_frames: {e}")

    def on_closing(self):
        """Handle application closing"""
        try:
            if hasattr(self, 'db_conn') and self.db_conn:
                self.db_conn.close()
                print("Database connection closed.")
        except Exception as e:
            print(f"Error closing database connection: {e}")
        finally:
            self.destroy()

    def __del__(self):
        """Destructor to ensure database connection is closed"""
        try:
            if hasattr(self, 'db_conn') and self.db_conn:
                self.db_conn.close()
        except:
            pass

if __name__ == "__main__":
    try:
        app = MainApp()
        
        # Handle window closing
        app.protocol("WM_DELETE_WINDOW", app.on_closing)
        
        # Start the application
        app.mainloop()
        
    except Exception as e:
        print(f"Error starting application: {e}")
        import traceback
        traceback.print_exc()