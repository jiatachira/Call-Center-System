import customtkinter as ctk
import pandas as pd
from tkinter import filedialog, messagebox
from ui_contact_card import ContactCard

class CallDashboardFrame(ctk.CTkFrame):
    def __init__(self, master, db_manager, **kwargs):
        super().__init__(master, **kwargs)
        
        self.db = db_manager
        
        self.current_base = None
        self.contacts_data = []
        self.card_widgets = []
        self.active_card_index = -1
        
        self._setup_ui()
        
    def _setup_ui(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- Top Bar (8 Statistics Cards in a Grid) ---
        self.stats_container = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_container.grid(row=0, column=0, sticky="ew", padx=20, pady=10)
        
        # Grid behavior: 4 columns, 2 rows
        for i in range(4):
            self.stats_container.grid_columnconfigure(i, weight=1)
            
        self.stat_labels = {}
        
        # Define the metrics and their display aesthetics
        metrics = [
            ("All Contacts", "#000000", "#ffffff"),     # Dark base, white text
            ("Called", "#17a2b8", "#ffffff"),           # Teal
            ("Pending", "#ffc107", "#000000"),          # Yellow
            ("Connected", "#0056b3", "#ffffff"),        # Blue
            ("Not Connected", "#6c757d", "#ffffff"),    # Gray
            ("No Answer", "#495057", "#ffffff"),        # Darker gray
            ("Reject", "#dc3545", "#ffffff"),           # Red 
            ("Confirm", "#28a745", "#ffffff")           # Green
        ]
        
        for idx, (title, bg_color, fg_color) in enumerate(metrics):
            row = idx // 4
            col = idx % 4
            
            card = ctk.CTkFrame(self.stats_container, fg_color=bg_color, corner_radius=8)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            
            # Use appropriate text color depending on light/dark mode for default elements, 
            # here we hardcode for the specified contrasting backgrounds
            val_lbl = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=24, weight="bold"), text_color=fg_color)
            val_lbl.pack(pady=(15, 0))
            
            title_lbl = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14, weight="bold"), text_color=fg_color)
            title_lbl.pack(pady=(0, 15))
            
            self.stat_labels[title] = val_lbl

        # --- Control Bar ---
        control_frame = ctk.CTkFrame(self, fg_color="transparent")
        control_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=5)
        control_frame.grid_columnconfigure(2, weight=1) # Push search to the right
        
        # Base Selector
        self.base_var = ctk.StringVar(value="Select Base")
        self.combo_base = ctk.CTkComboBox(control_frame, variable=self.base_var, values=[], 
                                          command=self.on_base_select, width=200, height=35)
        self.combo_base.grid(row=0, column=0, sticky="w")
        
        # Search Bar
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self.on_search)
        self.entry_search = ctk.CTkEntry(control_frame, textvariable=self.search_var, 
                                         placeholder_text="Search Name or Contact No...", width=250, height=35)
        self.entry_search.grid(row=0, column=2, sticky="e", padx=(0, 10))

        # Export Button
        self.btn_export = ctk.CTkButton(control_frame, text="Export Excel", command=self.export_to_excel,
                                        fg_color="#198754", hover_color="#157347", width=120, height=35)
        self.btn_export.grid(row=0, column=3, sticky="e")

        # --- Main Scrollable Area ---
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.grid(row=2, column=0, sticky="nsew", padx=20, pady=(10, 0))
        self.scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Explicit bindings for mouse scroll
        self.scroll_frame.bind_all("<MouseWheel>", self._on_mousewheel)
        self.scroll_frame.bind_all("<Button-4>", self._on_mousewheel)
        self.scroll_frame.bind_all("<Button-5>", self._on_mousewheel)

        # --- Bottom Navigation Bar ---
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.grid(row=3, column=0, sticky="ew", padx=20, pady=15)
        nav_frame.grid_columnconfigure((0, 3), weight=1)
        
        self.btn_prev = ctk.CTkButton(nav_frame, text="⬅ Previous Contact", command=self.prev_contact, 
                                      state="disabled", width=200, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_prev.grid(row=0, column=1, padx=10)
        
        self.btn_next = ctk.CTkButton(nav_frame, text="Next Contact ➡", command=self.next_contact, 
                                      state="disabled", width=200, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_next.grid(row=0, column=2, padx=10)

    # --- Data Loading Logic ---
    def refresh_bases(self):
        bases = self.db.get_all_bases()
        self.combo_base.configure(values=bases)
        if not bases:
            self.base_var.set("No bases available")
        elif self.current_base not in bases and self.current_base is None:
            self.base_var.set("Select Base")
            
    def on_base_select(self, choice):
        if choice == "Select Base" or choice == "No bases available":
            return
            
        self.current_base = choice
        self.search_var.set("") # Clear search
        self.load_contacts(self.db.get_contacts_by_base(self.current_base))
        self.update_stats()
        
    def update_stats(self):
        if not self.current_base:
            return
        stats_dict = self.db.get_base_statistics(self.current_base)
        for key, lbl in self.stat_labels.items():
            val = stats_dict.get(key, 0)
            lbl.configure(text=str(val))

    def on_search(self, *args):
        if not self.current_base:
            return
        query = self.search_var.get().strip()
        if not query:
            self.load_contacts(self.db.get_contacts_by_base(self.current_base))
        else:
            self.load_contacts(self.db.search_contacts(query, self.current_base))

    def load_contacts(self, contacts_list):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
            
        self.card_widgets.clear()
        self.contacts_data = contacts_list
        self.active_card_index = -1

        if not contacts_list:
            lbl = ctk.CTkLabel(self.scroll_frame, text="No contacts found.", font=ctk.CTkFont(size=16))
            lbl.pack(pady=20)
            self._update_nav_buttons()
            return

        for idx, contact in enumerate(contacts_list):
            card = ContactCard(master=self.scroll_frame, contact_data=contact, 
                               save_callback=self.on_status_save,
                               edit_callback=self.on_contact_edit,
                               next_callback=self.next_contact)
            card.pack(fill="x", pady=10, padx=10)
            self.card_widgets.append(card)
            
        # Select first contact by default
        if self.card_widgets:
            self.set_active_card(0)

    def on_status_save(self, contact_id, primary, secondary, comment):
        success = self.db.update_contact_status(contact_id, primary, secondary, comment)
        if success:
            self.update_stats()
            
    def on_contact_edit(self, contact_id, name, nic, c1, c2, wa):
        return self.db.update_contact_details(contact_id, name, nic, c1, c2, wa)

    def export_to_excel(self):
        # Determine export scope
        # If a base is actively selected, export that base. 
        # Otherwise, ask if they want to export the entire DB.
        
        export_query = "SELECT * FROM Contacts"
        params = ()
        scope_name = "All_Contacts"
        
        if self.current_base and self.current_base != "Select Base":
            if messagebox.askyesno("Export Scope", f"Do you want to export ONLY the currently selected base ('{self.current_base}')?\n\nClick 'No' to export the entire database."):
                export_query = "SELECT * FROM Contacts WHERE Base_Name = ?"
                params = (self.current_base,)
                scope_name = self.current_base.replace(" ", "_")

        # Get save location
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialfile=f"Export_{scope_name}.xlsx",
            title="Save Export File As",
            filetypes=[("Excel files", "*.xlsx")]
        )
        
        if not file_path:
            return
            
        try:
            with self.db._get_connection() as conn:
                df = pd.read_sql_query(export_query, conn, params=params)
                
            # Rearrange columns slightly to make it look clean (drop internal id)
            if 'id' in df.columns:
                df = df.drop(columns=['id'])
                
            df.to_excel(file_path, index=False)
            messagebox.showinfo("Export Successful", f"Successfully exported {len(df)} records\nto: {file_path}")
        except Exception as e:
            messagebox.showerror("Export Failed", f"An error occurred while exporting:\n{str(e)}")

    def _on_mousewheel(self, event):
        # Determine scroll direction and safely scroll the CTk scrollable frame's inner canvas.
        # Check if the scroll frame exists and is currently visible.
        if not self.scroll_frame.winfo_ismapped():
            return
            
        canvas = self.scroll_frame._parent_canvas
        if event.num == 4 or event.delta > 0:
            canvas.yview_scroll(-int(1), "units")
        elif event.num == 5 or event.delta < 0:
            canvas.yview_scroll(int(1), "units")

    # --- Navigation Logic ---
    def set_active_card(self, index):
        if index < 0 or index >= len(self.card_widgets):
            return
            
        if 0 <= self.active_card_index < len(self.card_widgets):
            old_card = self.card_widgets[self.active_card_index]
            # Restore the actual status color instead of forcing gray
            old_card._update_colors()
            old_card.configure(border_width=0)

        self.active_card_index = index
        active_card = self.card_widgets[self.active_card_index]
        # Highlight the active card with a crisp white border instead of overwriting its color
        active_card.configure(border_width=2, border_color="white")

        try:
            total_cards = len(self.card_widgets)
            if total_cards > 1:
                fraction = index / (total_cards - 1)
                self.scroll_frame._parent_canvas.yview_moveto(max(0.0, fraction - 0.1))
        except Exception:
            pass

        self._update_nav_buttons()

    def next_contact(self):
        if self.active_card_index < len(self.card_widgets) - 1:
            self.set_active_card(self.active_card_index + 1)

    def prev_contact(self):
        if self.active_card_index > 0:
            self.set_active_card(self.active_card_index - 1)

    def _update_nav_buttons(self):
        if self.active_card_index > 0:
            self.btn_prev.configure(state="normal")
        else:
            self.btn_prev.configure(state="disabled")
            
        if self.active_card_index < len(self.card_widgets) - 1 and self.active_card_index != -1:
            self.btn_next.configure(state="normal")
        else:
            self.btn_next.configure(state="disabled")
