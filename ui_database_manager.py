import customtkinter as ctk
from tkinter import filedialog, messagebox
from excel_handler import process_excel_upload

class DatabaseManagerFrame(ctk.CTkFrame):
    def __init__(self, master, db_manager, on_bases_changed_callback, **kwargs):
        super().__init__(master, **kwargs)
        
        self.db = db_manager
        self.on_bases_changed = on_bases_changed_callback
        
        self._setup_ui()
        self.refresh_bases_list()
        
    def _setup_ui(self):
        # Configure layout
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # --- Top Section: Upload ---
        upload_frame = ctk.CTkFrame(self, corner_radius=10)
        upload_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        
        title_lbl = ctk.CTkLabel(upload_frame, text="Upload New Contacts", font=ctk.CTkFont(size=20, weight="bold"))
        title_lbl.pack(pady=(20, 10))
        
        lbl_desc = ctk.CTkLabel(upload_frame, text="Select an Excel (.xlsx) file containing contacts.\nEnsure it has 'Name' and 'Contact No 1' columns.", text_color="gray")
        lbl_desc.pack(pady=5)
        
        # Upload Button
        self.btn_upload = ctk.CTkButton(upload_frame, text="Upload Excel File", command=self.upload_excel, 
                                        fg_color="#6f42c1", hover_color="#5a32a3", font=ctk.CTkFont(size=16, weight="bold"), height=40)
        self.btn_upload.pack(pady=20)
        
        # --- Bottom Section: View Existing Bases ---
        view_frame = ctk.CTkFrame(self, corner_radius=10)
        view_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        view_frame.grid_columnconfigure(0, weight=1)
        view_frame.grid_rowconfigure(1, weight=1)
        
        list_title = ctk.CTkLabel(view_frame, text="Existing Databases", font=ctk.CTkFont(size=18, weight="bold"))
        list_title.grid(row=0, column=0, sticky="w", padx=20, pady=15)
        
        self.scroll_bases = ctk.CTkScrollableFrame(view_frame)
        self.scroll_bases.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))

    def upload_excel(self):
        file_path = filedialog.askopenfilename(
            title="Select Excel File",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )
        if not file_path:
            return

        # Ask for Base Name
        dialog = ctk.CTkInputDialog(text="Enter Base Name for this upload (e.g., 'ICT-2025'):", title="Base Name")
        base_name = dialog.get_input()
        
        if not base_name or not base_name.strip():
            messagebox.showwarning("Warning", "Base Name is required.")
            return
            
        base_name = base_name.strip()

        try:
            new_contacts, duplicates_info = process_excel_upload(file_path, self.db)
            
            dup_msg = ""
            if duplicates_info:
                dup_count = len(duplicates_info)
                # Show up to 5 examples
                sample_dups = list(duplicates_info.items())[:5]
                samples_str = "\n".join([f"{num} (in {base})" for num, base in sample_dups])
                dup_msg = f"\n\nFound {dup_count} duplicates that will be ignored.\nExamples:\n{samples_str}"
                
                if dup_count > 5:
                    dup_msg += f"\n...and {dup_count - 5} more."
                    
            preview_msg = f"Ready to import {len(new_contacts)} new contacts into base '{base_name}'.{dup_msg}\n\nProceed?"
            
            if messagebox.askyesno("Upload Preview", preview_msg):
                inserted = self.db.insert_contacts(new_contacts, base_name)
                messagebox.showinfo("Success", f"Successfully imported {inserted} new contacts.")
                self.refresh_bases_list()
                
                # Notify parent to update dropdowns in Call Dashboard
                if self.on_bases_changed:
                    self.on_bases_changed()
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to process file:\n{str(e)}")

    def refresh_bases_list(self):
        for widget in self.scroll_bases.winfo_children():
            widget.destroy()
            
        bases = self.db.get_all_bases()
        if not bases:
            lbl = ctk.CTkLabel(self.scroll_bases, text="No databases found. Upload an Excel file to get started.", text_color="gray")
            lbl.pack(pady=20)
            return
            
        for base in bases:
            # Create a simple frame/row for each base
            row = ctk.CTkFrame(self.scroll_bases, fg_color=("gray85", "gray20"))
            row.pack(fill="x", pady=5, padx=5)
            
            lbl = ctk.CTkLabel(row, text=f"📂 {base}", font=ctk.CTkFont(size=14, weight="bold"))
            lbl.pack(side="left", padx=15, pady=10)
