import customtkinter as ctk
import os

from database import DatabaseManager
from ui_database_manager import DatabaseManagerFrame
from ui_call_dashboard import CallDashboardFrame

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Call Management System - Pro")
        self.geometry("1200x800")
        self.minsize(900, 600)

        self.db = DatabaseManager()

        self._setup_sidebar_layout()

    def _setup_sidebar_layout(self):
        # Grid layout for main window: 1 row, 2 columns (sidebar, main content)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(3, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Call System Pro", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 30))

        self.btn_nav_dashboard = ctk.CTkButton(self.sidebar_frame, text="Call Dashboard", 
                                               command=self.show_dashboard_view, height=40)
        self.btn_nav_dashboard.grid(row=1, column=0, padx=20, pady=10)

        self.btn_nav_database = ctk.CTkButton(self.sidebar_frame, text="Database Manager", 
                                              command=self.show_database_view, height=40)
        self.btn_nav_database.grid(row=2, column=0, padx=20, pady=10)

        # --- Frames Holder ---
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # Initialize the views
        self.view_dashboard = CallDashboardFrame(self.main_container, self.db)
        self.view_database = DatabaseManagerFrame(self.main_container, self.db, on_bases_changed_callback=self.view_dashboard.refresh_bases)

        # default view
        self.show_dashboard_view()

    def show_dashboard_view(self):
        # Update button colors
        self.btn_nav_dashboard.configure(fg_color=("gray75", "gray25"))
        self.btn_nav_database.configure(fg_color="transparent")

        # Swap frames
        self.view_database.grid_forget()
        self.view_dashboard.grid(row=0, column=0, sticky="nsew")
        
        # Ensure bases are fresh before showing
        self.view_dashboard.refresh_bases()

    def show_database_view(self):
        # Update button colors
        self.btn_nav_dashboard.configure(fg_color="transparent")
        self.btn_nav_database.configure(fg_color=("gray75", "gray25"))

        # Swap frames
        self.view_dashboard.grid_forget()
        self.view_database.grid(row=0, column=0, sticky="nsew")
        
        self.view_database.refresh_bases_list()

if __name__ == "__main__":
    app = App()
    app.mainloop()
