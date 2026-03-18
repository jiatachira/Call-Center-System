import pandas as pd
from typing import List, Dict, Tuple, Any

def process_excel_upload(file_path: str, db_manager) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """
    Reads an Excel file, extracts relevant columns, checks for duplicates,
    and returns a tuple of (new_contacts, duplicates_info).
    
    Duplicates info is a dict mapping Contact_No_1 to the Base_Name it belongs to.
    """
    try:
        # Read the Excel file, ensure contact numbers are read as strings
        df = pd.read_excel(file_path, dtype={"Contact No 1": str, "Contact No 2": str})
    except Exception as e:
        raise ValueError(f"Failed to read Excel file: {str(e)}")
        
    # Standardize column names or strip whitespace
    df.columns = df.columns.str.strip()
    
    # Required columns (at least Name and Contact No 1 should ideally exist, but we handle missing)
    expected_columns = [
        "Name", "NIC", "Contact No 1", "Contact No 2", 
        "Email", "Address"
    ]
    
    # Fill missing columns with empty strings
    for col in expected_columns:
        if col not in df.columns:
            df[col] = ""
            
    # Replace NaN/NaT with empty strings
    df = df.fillna("")
    
    # Convert to list of dicts
    contacts = df.to_dict('records')
    
    # We only care about valid contacts (they must at least have some Name or Contact No 1)
    # But for duplicate checking, Contact No 1 is crucial.
    # If a contact doesn't have Contact No 1, it's technically invalid for our unique constraint,
    # but let's just clean up empty spaces.
    for c in contacts:
        c["Name"] = str(c.get("Name", "")).strip()
        c["Contact No 1"] = str(c.get("Contact No 1", "")).strip()
        
    # Filter out completely empty rows where both Name and Contact No 1 are empty
    contacts = [c for c in contacts if c["Name"] or c["Contact No 1"]]
    
    # Extract all Contact No 1 for duplicate checking
    # Filter out empty Contact No 1 before checking DB to avoid matching blanks
    contact_numbers = [c["Contact No 1"] for c in contacts if c["Contact No 1"]]
    
    # Check duplicates using the DatabaseManager
    duplicates_info = db_manager.check_duplicate_contacts(contact_numbers)
    
    # Separate into new and duplicates
    new_contacts = []
    
    for contact in contacts:
        contact_no_1 = contact.get("Contact No 1", "")
        # If it's empty, or it's not in duplicates, it's new
        if not contact_no_1 or contact_no_1 not in duplicates_info:
            new_contacts.append(contact)
            
    return new_contacts, duplicates_info
