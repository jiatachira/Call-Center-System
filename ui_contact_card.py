import customtkinter as ctk
from typing import Callable, Dict, Any

class ContactCard(ctk.CTkFrame):
    # Centralized Color Configurations for Tier 2 statuses (Full background colors)
    STATUS_COLORS = {
        "Confirm": "#2E7D32",          # Material Green 800
        "Reject": "#C62828",           # Material Red 800
        "Next Session": "#1565C0",     # Material Blue 800
        "Wrong Number": "#E65100",     # Material Orange 900
        "Call Back": "#6A1B9A",        # Material Purple 800
        "No Answer": "#616161",        # Material Grey 700
        "Not Responding": "#37474F",   # Material Blue Grey 800
        "Call Cut": "#4E342E",         # Material Brown 800
        "Line Disconnected": "#212121" # Material Grey 900
    }

    def __init__(self, master, contact_data: Dict[str, Any], save_callback: Callable, edit_callback: Callable, next_callback: Callable, **kwargs):
        super().__init__(master, **kwargs)
        
        self.contact_data = contact_data
        self.save_callback = save_callback
        self.edit_callback = edit_callback
        self.next_callback = next_callback
        
        # Extract existing status and comment dynamically from the database fetch
        self.primary_status = contact_data.get('Primary_Status') or ""
        self.secondary_status = contact_data.get('Secondary_Status') or ""
        self.comment_text = contact_data.get('Optional_Comment') or ""
        
        self.selected_primary = self.primary_status
        self.selected_secondary = self.secondary_status

        self._setup_ui()
        self._update_colors()
        self._show_tier2_buttons(self.selected_primary)

    def _setup_ui(self):
        # --- Info Section (Display Mode) ---
        self.info_frame_display = ctk.CTkFrame(self, fg_color="transparent")
        self.info_frame_display.pack(fill="x", padx=10, pady=5)
        self.info_frame_display.grid_columnconfigure(0, weight=1)
        
        self.name_lbl = ctk.CTkLabel(self.info_frame_display, text=f"{self.contact_data.get('Name', 'Unknown')}", 
                                font=ctk.CTkFont(size=18, weight="bold"))
        self.name_lbl.grid(row=0, column=0, sticky="w", padx=(0, 20))
        
        self.contact1_lbl = ctk.CTkLabel(self.info_frame_display, text=f"📞 {self.contact_data.get('Contact_No_1', '')}", 
                                    font=ctk.CTkFont(size=16, weight="bold"), text_color="#17a2b8")
        self.contact1_lbl.grid(row=0, column=1, sticky="w")
        
        # Edit Info Button
        self.btn_edit = ctk.CTkButton(self.info_frame_display, text="Edit Info", width=80,
                                      command=self._enter_edit_mode, fg_color="#F57F17", text_color="white", hover_color="#F9A825") # Yellow 800/900
        self.btn_edit.grid(row=0, column=2, sticky="e", padx=10)
        
        # Other details label
        self.details_lbl = ctk.CTkLabel(self.info_frame_display, text=self._format_details_text(), font=ctk.CTkFont(size=12), text_color="gray")
        self.details_lbl.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))

        # --- Info Section (Edit Mode) ---
        self.info_frame_edit = ctk.CTkFrame(self, fg_color="transparent")
        # Hidden by default

        # --- Comment Section (Above Tier buttons) ---
        self.comment_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.comment_frame.pack(fill="x", padx=10, pady=5)
        
        self.comment_entry = ctk.CTkEntry(self.comment_frame, placeholder_text="Optional Comment...", width=400)
        self.comment_entry.pack(side="left", padx=5)
        if self.comment_text:
            self.comment_entry.insert(0, self.comment_text)

        # --- Status Selection Section ---
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.pack(fill="x", padx=10, pady=5)
        
        # Tier 1 Buttons
        self.t1_frame = ctk.CTkFrame(self.status_frame, fg_color="transparent")
        self.t1_frame.pack(fill="x", pady=2)
        
        self.btn_connected = ctk.CTkButton(self.t1_frame, text="Connected", 
                                           command=lambda: self._select_primary("Connected"))
        self.btn_connected.pack(side="left", padx=5)
        
        self.btn_not_connected = ctk.CTkButton(self.t1_frame, text="Not Connected", 
                                               command=lambda: self._select_primary("Not Connected"))
        self.btn_not_connected.pack(side="left", padx=5)

        # Tier 2 Frame (Dynamic)
        self.t2_frame = ctk.CTkFrame(self.status_frame, fg_color="transparent")
        self.t2_frame.pack(fill="x", pady=5)

        self._update_t1_buttons()

    def _format_details_text(self):
        wa_text = f" | WhatsApp: {self.contact_data.get('WhatsApp_No', '-')}" if self.contact_data.get('WhatsApp_No') else ""
        return f"NIC: {self.contact_data.get('NIC', '-')} | " \
               f"Alt Contact: {self.contact_data.get('Contact_No_2', '-')} | " \
               f"Email: {self.contact_data.get('Email', '-')} | " \
               f"Address: {self.contact_data.get('Address', '-')}{wa_text}"

    def _select_primary(self, status: str):
        self.selected_primary = status
        self.selected_secondary = ""
        self._update_t1_buttons()
        self._show_tier2_buttons(status)
        
    def _select_secondary(self, status: str):
        self.selected_secondary = status
        self._update_t2_buttons()
        self._save_status()

    def _update_t1_buttons(self):
        if self.selected_primary == "Connected":
            self.btn_connected.configure(fg_color="#1976D2") # Material Blue 700
            self.btn_not_connected.configure(fg_color=["#3B8ED0", "#1F6AA5"]) 
        elif self.selected_primary == "Not Connected":
            self.btn_not_connected.configure(fg_color="#1976D2") # Material Blue 700
            self.btn_connected.configure(fg_color=["#3B8ED0", "#1F6AA5"]) 
        else:
            self.btn_connected.configure(fg_color=["#3B8ED0", "#1F6AA5"])
            self.btn_not_connected.configure(fg_color=["#3B8ED0", "#1F6AA5"])

    def _show_tier2_buttons(self, primary_status: str):
        for widget in self.t2_frame.winfo_children():
            widget.destroy()

        if not primary_status:
            return

        options = []
        if primary_status == "Connected":
            options = ["Confirm", "Reject", "Next Session", "Wrong Number", "Call Back"]
        elif primary_status == "Not Connected":
            options = ["No Answer", "Not Responding", "Call Cut", "Line Disconnected"]

        for opt in options:
            color = self.STATUS_COLORS.get(opt, "gray")
            btn = ctk.CTkButton(self.t2_frame, text=opt, fg_color=color, hover_color=color,
                                command=lambda o=opt: self._select_secondary(o))
            btn.pack(side="left", padx=2, pady=2)
            
        self._update_t2_buttons()

    def _update_t2_buttons(self):
        for widget in self.t2_frame.winfo_children():
            if isinstance(widget, ctk.CTkButton):
                if widget.cget("text") == self.selected_secondary:
                    widget.configure(border_width=2, border_color="white")
                else:
                    widget.configure(border_width=0)

    def _save_status(self):
        comment = self.comment_entry.get()
        if self.selected_primary and self.selected_secondary:
            self.primary_status = self.selected_primary
            self.secondary_status = self.selected_secondary
            self.comment_text = comment
            
            self.save_callback(
                self.contact_data['id'], 
                self.primary_status, 
                self.secondary_status, 
                self.comment_text
            )
            self._update_colors()
            
    def _update_colors(self):
        if self.secondary_status in self.STATUS_COLORS:
            color = self.STATUS_COLORS[self.secondary_status]
            self.configure(fg_color=color)
            self.name_lbl.configure(text_color="white")
            self.contact1_lbl.configure(text_color="white")
            self.details_lbl.configure(text_color="gray90")
        else:
            self.configure(fg_color=("gray90", "gray13"))
            self.name_lbl.configure(text_color=("black", "white"))
            self.contact1_lbl.configure(text_color="#17a2b8")
            self.details_lbl.configure(text_color="gray")

    def _enter_edit_mode(self):
        """Swaps display labels for entry fields inline."""
        # Hide the original Display widgets explicitly
        self.name_lbl.grid_forget()
        self.contact1_lbl.grid_forget()
        self.details_lbl.grid_forget()
        self.btn_edit.grid_forget()

        # Create and display Entry widgets in place
        self.edit_widgets = []
        
        self.entry_name = ctk.CTkEntry(self.info_frame_display, width=150, placeholder_text="Name")
        self.entry_name.grid(row=0, column=0, sticky="w", padx=(0, 10), pady=2)
        self.entry_name.insert(0, self.contact_data.get('Name') or '')
        self.edit_widgets.append(self.entry_name)
        
        self.entry_nic = ctk.CTkEntry(self.info_frame_display, width=150, placeholder_text="NIC")
        self.entry_nic.grid(row=0, column=1, sticky="w", padx=(0, 10), pady=2)
        self.entry_nic.insert(0, self.contact_data.get('NIC') or '')
        self.edit_widgets.append(self.entry_nic)
        
        self.entry_c1 = ctk.CTkEntry(self.info_frame_display, width=150, placeholder_text="Contact 1")
        self.entry_c1.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=2)
        self.entry_c1.insert(0, self.contact_data.get('Contact_No_1') or '')
        self.edit_widgets.append(self.entry_c1)
        
        self.entry_c2 = ctk.CTkEntry(self.info_frame_display, width=150, placeholder_text="Contact 2")
        self.entry_c2.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=2)
        self.entry_c2.insert(0, self.contact_data.get('Contact_No_2') or '')
        self.edit_widgets.append(self.entry_c2)
        
        self.entry_wa = ctk.CTkEntry(self.info_frame_display, width=150, placeholder_text="WhatsApp No")
        self.entry_wa.grid(row=2, column=0, sticky="w", padx=(0, 10), pady=2)
        self.entry_wa.insert(0, self.contact_data.get('WhatsApp_No') or '')
        self.edit_widgets.append(self.entry_wa)

        # Create Action Buttons in place of Edit Info
        self.btn_save = ctk.CTkButton(self.info_frame_display, text="Save & Next", width=100, 
                                      command=self._save_edits, fg_color="#2E7D32", hover_color="#1B5E20") # Green 800/900
        self.btn_save.grid(row=0, column=2, sticky="e", padx=10, pady=2)
        self.edit_widgets.append(self.btn_save)
        
        self.btn_cancel = ctk.CTkButton(self.info_frame_display, text="Cancel", width=100, 
                                        command=self._cancel_edits, fg_color="#C62828", hover_color="#B71C1C") # Red 800/900
        self.btn_cancel.grid(row=1, column=2, sticky="e", padx=10, pady=2)
        self.edit_widgets.append(self.btn_cancel)

    def _save_edits(self):
        new_name = self.entry_name.get()
        new_nic = self.entry_nic.get()
        new_c1 = self.entry_c1.get()
        new_c2 = self.entry_c2.get()
        new_wa = self.entry_wa.get()
        
        # database.py invokes conn.commit() inside update_contact_details
        success = self.edit_callback(self.contact_data['id'], new_name, new_nic, new_c1, new_c2, new_wa)
        
        if success:
            self.contact_data['Name'] = new_name
            self.contact_data['NIC'] = new_nic
            self.contact_data['Contact_No_1'] = new_c1
            self.contact_data['Contact_No_2'] = new_c2
            self.contact_data['WhatsApp_No'] = new_wa
            
            # Refresh Labels
            self.name_lbl.configure(text=new_name)
            self.contact1_lbl.configure(text=f"📞 {new_c1}")
            self.details_lbl.configure(text=self._format_details_text())
            
            # Destroy edit widgets and restore display logic
            self._cancel_edits()
            
            # Trigger downstream navigation sequentially
            if hasattr(self, 'next_callback') and callable(self.next_callback):
                self.next_callback()
        else:
            from tkinter import messagebox
            messagebox.showerror("Update Failed", "Could not save details. Contact No 1 may already exist.")

    def _cancel_edits(self):
        # Destroy the CTkEntry widgets and action buttons 
        if hasattr(self, 'edit_widgets'):
            for widget in self.edit_widgets:
                widget.destroy()
            self.edit_widgets.clear()
            
        # Restore the original CTkLabel widgets and the "Edit Info" button
        self.name_lbl.grid(row=0, column=0, sticky="w", padx=(0, 20))
        self.contact1_lbl.grid(row=0, column=1, sticky="w")
        self.btn_edit.grid(row=0, column=2, sticky="e", padx=10)
        self.details_lbl.grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 0))