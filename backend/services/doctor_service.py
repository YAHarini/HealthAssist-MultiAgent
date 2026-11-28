from database.db import get_connection
from typing import List, Dict, Any


def get_all_doctors() -> List[Dict[str, Any]]:
    """Fetch all doctors from database"""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT * FROM doctors"
        cursor.execute(query)

        doctors = cursor.fetchall()

        cursor.close()
        conn.close()

        return doctors
    
    except Exception as e:
        return []