import sqlite3
import os
from typing import List, Dict, Any, Tuple

class DatabaseManager:
    def __init__(self, db_path="calls_database.sqlite"):
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _initialize_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Create the Contacts table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS Contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name TEXT,
                    NIC TEXT,
                    Contact_No_1 TEXT UNIQUE,
                    Contact_No_2 TEXT,
                    Email TEXT,
                    Address TEXT,
                    Base_Name TEXT,
                    Primary_Status TEXT,
                    Secondary_Status TEXT,
                    Optional_Comment TEXT,
                    WhatsApp_No TEXT
                )
            """)
            
            # Safe Auto-Migration: Attempt to add WhatsApp_No column to existing legacy databases
            try:
                cursor.execute("ALTER TABLE Contacts ADD COLUMN WhatsApp_No TEXT")
            except sqlite3.OperationalError:
                # Column already exists
                pass
                
            conn.commit()

    def check_duplicate_contacts(self, contact_numbers: List[str]) -> Dict[str, str]:
        """
        Checks a list of Contact_No_1 against the database.
        Returns a dictionary mapping the duplicate Contact_No_1 to the Base_Name they belong to.
        """
        if not contact_numbers:
            return {}

        duplicates = {}
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # SQLite query with placeholders
            placeholders = ','.join(['?'] * len(contact_numbers))
            query = f"SELECT Contact_No_1, Base_Name FROM Contacts WHERE Contact_No_1 IN ({placeholders})"
            cursor.execute(query, tuple(contact_numbers))
            
            for row in cursor.fetchall():
                duplicates[str(row[0])] = row[1]
                
        return duplicates

    def insert_contacts(self, contacts_data: List[Dict[str, Any]], base_name: str) -> int:
        """
        Inserts new contacts. Ignores duplicates based on the UNIQUE constraint on Contact_No_1.
        Returns the number of rows inserted.
        """
        inserted_count = 0
        with self._get_connection() as conn:
            cursor = conn.cursor()
            query = """
                INSERT OR IGNORE INTO Contacts (
                    Name, NIC, Contact_No_1, Contact_No_2, Email, Address, 
                    Base_Name, Primary_Status, Secondary_Status, Optional_Comment, WhatsApp_No
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            for contact in contacts_data:
                # Provide reasonable defaults for missing optional fields
                cursor.execute(query, (
                    contact.get('Name', ''),
                    contact.get('NIC', ''),
                    str(contact.get('Contact No 1', '')),
                    str(contact.get('Contact No 2', '')),
                    contact.get('Email', ''),
                    contact.get('Address', ''),
                    base_name,
                    None,  # Primary_Status starts empty
                    None,  # Secondary_Status starts empty
                    None,  # Optional_Comment starts empty
                    contact.get('WhatsApp_No', '')
                ))
                inserted_count += cursor.rowcount
            conn.commit()
            
        return inserted_count

    def get_all_bases(self) -> List[str]:
        """Returns a list of all unique Base_Names in the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT Base_Name FROM Contacts ORDER BY Base_Name")
            return [row[0] for row in cursor.fetchall() if row[0]]

    def get_contacts_by_base(self, base_name: str) -> List[Dict[str, Any]]:
        """Returns all contacts for a given base as a list of dictionaries."""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row  # To return dictionary-like objects
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM Contacts WHERE Base_Name = ?", (base_name,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def update_contact_status(self, contact_id: int, primary: str, secondary: str, comment: str) -> bool:
        """Updates the status and comment for a specific contact."""
        conn = None
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Using the primary key 'id' is the most robust identifier,
            # as it guarantees the specific row even if phone numbers change.
            update_query = """
                UPDATE Contacts 
                SET Primary_Status = ?, Secondary_Status = ?, Optional_Comment = ?
                WHERE id = ?
            """
            
            cursor.execute(update_query, (primary, secondary, comment, contact_id))
            conn.commit()
            
            return cursor.rowcount > 0
            
        except sqlite3.Error as e:
            print(f"Database error while updating status: {e}")
            if conn:
                conn.rollback()
            return False
            
        except Exception as e:
            print(f"Unexpected error while updating status: {e}")
            if conn:
                conn.rollback()
            return False
            
        finally:
            if conn:
                conn.close()

    def update_contact_details(self, contact_id: int, name: str, nic: str, contact_no_1: str, contact_no_2: str, whatsapp_no: str) -> bool:
        """Updates core details of a contact including WhatsApp No."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    UPDATE Contacts 
                    SET Name = ?, NIC = ?, Contact_No_1 = ?, Contact_No_2 = ?, WhatsApp_No = ?
                    WHERE id = ?
                """, (name, nic, contact_no_1, contact_no_2, whatsapp_no, contact_id))
                conn.commit()
                return cursor.rowcount > 0
            except sqlite3.IntegrityError:
                # Could happen if Contact_No_1 violates UNIQUE constraint
                return False

    def search_contacts(self, query_text: str, base_name: str) -> List[Dict[str, Any]]:
        """Searches contacts in a base by Name or Contact_No_1."""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            search_pattern = f"%{query_text}%"
            query = """
                SELECT * FROM Contacts 
                WHERE Base_Name = ? AND (Name LIKE ? OR Contact_No_1 LIKE ?)
            """
            cursor.execute(query, (base_name, search_pattern, search_pattern))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_base_statistics(self, base_name: str) -> Dict[str, int]:
        """
        Returns stats for a specific base encompassing all necessary metrics:
        All Contacts, Called, Pending, Connected, Not Connected, No Answer, Reject, Confirm.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = """
                SELECT 
                    COUNT(*) as All_Contacts,
                    SUM(CASE WHEN Primary_Status IS NOT NULL AND Primary_Status != '' THEN 1 ELSE 0 END) as Called,
                    SUM(CASE WHEN Primary_Status IS NULL OR Primary_Status = '' THEN 1 ELSE 0 END) as Pending,
                    SUM(CASE WHEN Primary_Status = 'Connected' THEN 1 ELSE 0 END) as Connected,
                    SUM(CASE WHEN Primary_Status = 'Not Connected' THEN 1 ELSE 0 END) as Not_Connected,
                    SUM(CASE WHEN Secondary_Status = 'No Answer' THEN 1 ELSE 0 END) as No_Answer,
                    SUM(CASE WHEN Secondary_Status = 'Reject' THEN 1 ELSE 0 END) as Reject,
                    SUM(CASE WHEN Secondary_Status = 'Confirm' THEN 1 ELSE 0 END) as Confirm
                FROM Contacts 
                WHERE Base_Name = ?
            """
            cursor.execute(query, (base_name,))
            row = cursor.fetchone()
            
            # If row is None or row[0] is 0, defaults to 0
            stats = {
                "All Contacts": row[0] or 0,
                "Called": row[1] or 0,
                "Pending": row[2] or 0,
                "Connected": row[3] or 0,
                "Not Connected": row[4] or 0,
                "No Answer": row[5] or 0,
                "Reject": row[6] or 0,
                "Confirm": row[7] or 0
            }
            
            return stats
