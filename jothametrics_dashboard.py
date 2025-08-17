import customtkinter as ctk
import tkinter as tk

class JothaMetricsDashboard(ctk.CTkFrame):
    def __init__(self, parent, controller, db_conn=None):
        super().__init__(parent)
        self.controller = controller
        self.db_conn = db_conn  # Shared DB connection (unused here, but available)

        self.setup_ui()
    
    def setup_ui(self):
        # Header frame
        header_frame = ctk.CTkFrame(
            self, 
            fg_color="#1B1B22",
            corner_radius=0,
            height=200
        )
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)  # Maintain fixed height
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="JOTHAMETRICS",
            font=ctk.CTkFont(family="Arial", size=48, weight="bold"),
            text_color="white"
        )
        title_label.pack(pady=(30, 10))
        
        # Subtitle
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="SMART INVENTORY AND PROFIT TRACKING",
            font=ctk.CTkFont(family="Arial", size=16, weight="normal"),
            text_color="white"
        )
        subtitle_label.pack(pady=(0, 5))
        
        # Tagline
        tagline_label = ctk.CTkLabel(
            header_frame,
            text="Know Better, Manage Better!",
            font=ctk.CTkFont(family="Arial", size=14, slant="italic"),
            text_color="white"
        )
        tagline_label.pack(pady=(0, 20))
        
        # Buttons container frame
        buttons_container = ctk.CTkFrame(
            self,
            fg_color="white",
            corner_radius=0
        )
        buttons_container.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Create a centered frame for buttons with fixed positioning
        buttons_center_frame = ctk.CTkFrame(
            buttons_container,
            fg_color="transparent",
            width=350,
            height=400
        )
        buttons_center_frame.pack(expand=True)
        buttons_center_frame.pack_propagate(False)  # Prevent size changes
        
        # Create individual buttons with their own containers
        self.buttons = {}
        
        # Products Management Button
        products_container = ctk.CTkFrame(
            buttons_center_frame,
            fg_color="transparent",
            width=320,
            height=60
        )
        products_container.pack(pady=8)
        products_container.pack_propagate(False)
        
        self.products_btn = self.create_hover_button(
            products_container, 
            "Products Management", 
            "#7977C0",  # Purple
            self.products_management_action
        )
        self.products_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.buttons['products'] = self.products_btn
        
        # Inventory Management Button
        inventory_container = ctk.CTkFrame(
            buttons_center_frame,
            fg_color="transparent",
            width=320,
            height=60
        )
        inventory_container.pack(pady=8)
        inventory_container.pack_propagate(False)
        
        self.inventory_btn = self.create_hover_button(
            inventory_container, 
            "Inventory Management", 
            "#5451A4",  # Purple
            self.inventory_management_action
        )
        self.inventory_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.buttons['inventory'] = self.inventory_btn
        
        # Sales Management Button
        sales_container = ctk.CTkFrame(
            buttons_center_frame,
            fg_color="transparent",
            width=320,
            height=60
        )
        sales_container.pack(pady=8)
        sales_container.pack_propagate(False)
        
        self.sales_btn = self.create_hover_button(
            sales_container, 
            "Sales Management", 
            "#322F88",  # Purple
            self.sales_management_action
        )
        self.sales_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.buttons['sales'] = self.sales_btn
        
        # Expenses Management Button
        expenses_container = ctk.CTkFrame(
            buttons_center_frame,
            fg_color="transparent",
            width=320,
            height=60
        )
        expenses_container.pack(pady=8)
        expenses_container.pack_propagate(False)
        
        self.expenses_btn = self.create_hover_button(
            expenses_container, 
            "Expenses Management", 
            "#242175",  # Purple
            self.expenses_management_action
        )
        self.expenses_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.buttons['expenses'] = self.expenses_btn
        
        # Profits/Loss Tracking Button
        profits_container = ctk.CTkFrame(
            buttons_center_frame,
            fg_color="transparent",
            width=320,
            height=60
        )
        profits_container.pack(pady=8)
        profits_container.pack_propagate(False)
        
        self.profits_btn = self.create_hover_button(
            profits_container, 
            "Profits/Loss Tracking", 
            "#15125D",  # Purple
            self.profits_tracking_action
        )
        self.profits_btn.place(relx=0.5, rely=0.5, anchor="center")
        self.buttons['profits'] = self.profits_btn

        # Exit Button Container (positioned at bottom left)
        exit_container = ctk.CTkFrame(
            buttons_container,
            fg_color="transparent",
            width=120,
            height=50
        )
        exit_container.pack(side="left", anchor="sw", padx=20, pady=20)
        exit_container.pack_propagate(False)
        
        self.exit_btn = self.create_exit_button(exit_container)
        self.exit_btn.place(relx=0.5, rely=0.5, anchor="center")
    
    def create_hover_button(self, parent, text, color, command):
        # Create button with custom styling
        button = ctk.CTkButton(
            parent,
            text=text,
            width=300,
            height=50,
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
            fg_color=color,  # Custom color
            text_color="white",
            corner_radius=25,
            command=command
        )
        
        # Store original size for smooth animation
        button.original_width = 300
        button.original_height = 50
        button.animation_running = False
        button.animation_id = None
        
        # Bind hover events for smooth effects
        button.bind("<Enter>", lambda e: self.on_hover_enter(button))
        button.bind("<Leave>", lambda e: self.on_hover_leave(button))
        
        return button
        
    def create_exit_button(self, parent):
        # Create exit button with square-ish design
        exit_button = ctk.CTkButton(
            parent,
            text="EXIT",
            width=100,
            height=40,
            font=ctk.CTkFont(family="Arial", size=14, weight="bold"),
            fg_color="#dc2626",  # Dark red
            hover_color="#b91c1c",  # Darker red on hover
            text_color="white",
            corner_radius=8,  # Less rounded for square-ish look
            command=self.show_exit_confirmation
        )
        
        # Store animation properties
        exit_button.original_width = 100
        exit_button.original_height = 40
        exit_button.animation_running = False
        exit_button.animation_id = None
        
        # Bind hover events
        exit_button.bind("<Enter>", lambda e: self.on_exit_hover_enter(exit_button))
        exit_button.bind("<Leave>", lambda e: self.on_exit_hover_leave(exit_button))
        
        return exit_button
    
    def on_exit_hover_enter(self, button):
        # Smaller scaling for exit button
        self.animate_button(button, 105, 42)
        
    def on_exit_hover_leave(self, button):
        # Return to original size
        self.animate_button(button, 100, 40)
    
    def show_exit_confirmation(self):
        # Create custom confirmation dialog
        self.confirmation_window = ctk.CTkToplevel(self.controller)  # Use controller (main window)
        self.confirmation_window.title("")
        self.confirmation_window.geometry("400x250")
        self.confirmation_window.configure(fg_color="#1a1a1a")
        self.confirmation_window.resizable(False, False)
        
        # Make it modal
        self.confirmation_window.transient(self.controller)
        self.confirmation_window.grab_set()
        
        # Center the window relative to main app
        self.confirmation_window.update_idletasks()
        x = (self.confirmation_window.winfo_screenwidth() // 2) - (self.confirmation_window.winfo_width() // 2)
        y = (self.confirmation_window.winfo_screenheight() // 2) - (self.confirmation_window.winfo_height() // 2)
        self.confirmation_window.geometry(f"+{x}+{y}")
        
        # Main container
        main_container = ctk.CTkFrame(
            self.confirmation_window,
            fg_color="#2a2a2a",
            corner_radius=15
        )
        main_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Warning icon and title container
        header_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        header_frame.pack(pady=(20, 10))
        
        # Warning icon
        warning_label = ctk.CTkLabel(
            header_frame,
            text="⚠️",
            font=ctk.CTkFont(size=32)
        )
        warning_label.pack(side="left", padx=(0, 10))
        
        # Title
        title_label = ctk.CTkLabel(
            header_frame,
            text="Exit Confirmation",
            font=ctk.CTkFont(family="Arial", size=18, weight="bold"),
            text_color="#ffffff"
        )
        title_label.pack(side="left")
        
        # Message
        message_label = ctk.CTkLabel(
            main_container,
            text="Are you sure you want to Exit?",
            font=ctk.CTkFont(family="Arial", size=16),
            text_color="#cccccc"
        )
        message_label.pack(pady=(10, 30))
        
        # Buttons container
        buttons_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        buttons_frame.pack(pady=(0, 20))
        
        # Yes button
        yes_button = ctk.CTkButton(
            buttons_frame,
            text="YES",
            width=100,
            height=40,
            font=ctk.CTkFont(family="Arial", size=14, weight="bold"),
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="white",
            corner_radius=8,
            command=self.confirm_exit
        )
        yes_button.pack(side="left", padx=(0, 20))
        
        # No button
        no_button = ctk.CTkButton(
            buttons_frame,
            text="NO",
            width=100,
            height=40,
            font=ctk.CTkFont(family="Arial", size=14, weight="bold"),
            fg_color="#4a5568",
            hover_color="#2d3748",
            text_color="white",
            corner_radius=8,
            command=self.cancel_exit
        )
        no_button.pack(side="left")
        
        # Focus on No button by default (safer choice)
        no_button.focus()
    
    def confirm_exit(self):
        # Close confirmation window and exit application
        self.confirmation_window.destroy()
        self.controller.quit()  # Quit the main app
        self.controller.destroy()
    
    def cancel_exit(self):
        # Close confirmation window only
        self.confirmation_window.destroy()
    
    def animate_button(self, button, target_width, target_height):
        # Cancel any running animation
        if hasattr(button, 'animation_id') and button.animation_id:
            button.after_cancel(button.animation_id)
        
        button.target_width = target_width
        button.target_height = target_height
        button.animation_running = True
        
        self.smooth_resize(button)
    
    def smooth_resize(self, button):
        if not button.animation_running:
            return
            
        current_width = button.cget("width")
        current_height = button.cget("height")
        
        # Calculate differences
        width_diff = button.target_width - current_width
        height_diff = button.target_height - current_height
        
        # Check if animation is complete (within 1 pixel tolerance)
        if abs(width_diff) <= 1 and abs(height_diff) <= 1:
            # Animation complete - set final values
            button.configure(width=button.target_width, height=button.target_height)
            button.animation_running = False
            button.animation_id = None
            return
        
        # Calculate smooth step (30% of remaining distance)
        step_width = width_diff * 0.3
        step_height = height_diff * 0.3
        
        # Ensure minimum step size for small movements
        if abs(step_width) < 0.5 and width_diff != 0:
            step_width = 1 if width_diff > 0 else -1
        if abs(step_height) < 0.5 and height_diff != 0:
            step_height = 1 if height_diff > 0 else -1
        
        # Apply new size
        new_width = max(1, int(current_width + step_width))
        new_height = max(1, int(current_height + step_height))
        
        try:
            button.configure(width=new_width, height=new_height)
            
            # Schedule next animation frame
            button.animation_id = button.after(16, lambda: self.smooth_resize(button))
        except tk.TclError:
            # Handle case where button is destroyed during animation
            button.animation_running = False
    
    def on_hover_enter(self, button):
        # Start smooth scaling animation
        self.animate_button(button, 310, 52)
        
    def on_hover_leave(self, button):
        # Return to original size smoothly
        self.animate_button(button, 300, 50)
    
    # Individual button action methods
    def products_management_action(self):
        """Handle Products Management button click"""
        self.controller.show_frame("ProductsOnBoardPage")
    
    def inventory_management_action(self):
        """Handle Inventory Management button click"""
        self.controller.show_frame("RestockingModule")
    
    def sales_management_action(self):
        """Handle Sales Management button click"""
        self.controller.show_frame("SalesRecordingModule")
    
    def expenses_management_action(self):
        """Handle Expenses Management button click"""
        self.controller.show_frame("ExpenseRecording")
    
    def profits_tracking_action(self):
        """Handle Profits/Loss Tracking button click"""
        self.controller.show_frame("ProfitLossReporting")

# For isolated testing (uncomment to test this page alone, then re-comment for full app)
# if __name__ == "__main__":
#     ctk.set_appearance_mode("dark")
#     ctk.set_default_color_theme("blue")
#     test_root = ctk.CTk()
#     test_root.title("Test Dashboard")
#     test_root.geometry("800x600")
#     frame = JothaMetricsDashboard(parent=test_root, controller=test_root, db_conn=None)
#     frame.pack(fill="both", expand=True)
#     test_root.mainloop()
