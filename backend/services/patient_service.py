from database.db import get_connection
from services.auth_service import verify_password, get_password_hash
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def get_patient_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Retrieve patient by email from database"""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT patient_id, email, password_hash, full_name, phone
        FROM patients
        WHERE email = %s
        """

        cursor.execute(query, (email,))
        patient = cursor.fetchone()

        cursor.close()
        conn.close()

        return patient
    except Exception as e:
        logger.error(f"Error retrieving patient by email: {str(e)}")
        return None


def authenticate_patient(email: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticate patient with email and password"""
    try:
        patient = get_patient_by_email(email)

        if not patient:
            logger.warning(f"Login attempt with non-existent email: {email}")
            return None

        if not verify_password(password, patient["password_hash"]):
            logger.warning(f"Invalid password for email: {email}")
            return None

        # Return patient info without password hash
        return {
            "patient_id": patient["patient_id"],
            "email": patient["email"],
            "full_name": patient["full_name"],
            "phone": patient["phone"]
        }
    except Exception as e:
        logger.error(f"Error authenticating patient: {str(e)}")
        return None


def create_patient(email: str, password: str, full_name: str, phone: str) -> Optional[Dict[str, Any]]:
    """Register a new patient"""
    try:
        # Check if patient already exists
        existing = get_patient_by_email(email)
        if existing:
            logger.warning(f"Signup attempt with existing email: {email}")
            return {"error": "Email already registered"}

        # Hash password
        password_hash = get_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        INSERT INTO patients (email, password_hash, full_name, phone)
        VALUES (%s, %s, %s, %s)
        """

        cursor.execute(query, (email, password_hash, full_name, phone))
        conn.commit()

        # Get the created patient ID
        patient_id = cursor.lastrowid

        cursor.close()
        conn.close()

        logger.info(f"New patient registered: {email} (ID: {patient_id})")

        return {
            "patient_id": patient_id,
            "email": email,
            "full_name": full_name,
            "phone": phone
        }
    except Exception as e:
        logger.error(f"Error creating patient: {str(e)}")
        return {"error": f"Failed to register patient: {str(e)}"}


def get_patient_by_id(patient_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve patient by ID"""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT patient_id, email, full_name, phone
        FROM patients
        WHERE patient_id = %s
        """

        cursor.execute(query, (patient_id,))
        patient = cursor.fetchone()

        cursor.close()
        conn.close()

        return patient
    except Exception as e:
        logger.error(f"Error retrieving patient by ID: {str(e)}")
        return None


def update_patient_profile(patient_id: int, full_name: str, email: str, phone: str) -> Optional[Dict[str, Any]]:
    """Update patient profile details."""
    try:
        existing_patient = get_patient_by_id(patient_id)
        if not existing_patient:
            return {"error": "Patient not found"}

        email_owner = get_patient_by_email(email)
        if email_owner and int(email_owner["patient_id"]) != int(patient_id):
            return {"error": "Email already registered"}

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        UPDATE patients
        SET full_name = %s, email = %s, phone = %s
        WHERE patient_id = %s
        """

        cursor.execute(query, (full_name, email, phone, patient_id))
        conn.commit()

        cursor.close()
        conn.close()

        return get_patient_by_id(patient_id)
    except Exception as e:
        logger.error(f"Error updating patient profile: {str(e)}")
        return {"error": f"Failed to update patient profile: {str(e)}"}
