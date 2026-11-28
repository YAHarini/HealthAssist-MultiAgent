from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, Optional
from datetime import datetime
from services.doctor_service import get_all_doctors
from services.chat_service import handle_chat
from services.patient_service import (
    authenticate_patient,
    create_patient,
    get_patient_by_id,
    update_patient_profile,
)
from services.appointment_service import (
    book_appointment,
    get_patient_appointments,
    reschedule_appointment,
    cancel_appointment,
    get_doctor_availability,
    get_doctor_slot_status,
)
from services.auth_service import create_access_token, verify_token, Token
from utils.date_parser import parse_date, parse_time
from memory.session_memory import clear_session
import logging

logger = logging.getLogger(__name__)

app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# HELPER: Extract patient ID from JWT token
# =====================================================

def get_patient_id_from_token(authorization: Optional[str] = Header(None)) -> int:
    """Extract and verify patient ID from JWT token in Authorization header"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization token")
    
    try:
        # Extract token from "Bearer token_string"
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid authentication scheme")
        
        token_data = verify_token(token)
        if not token_data or token_data.patient_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return token_data.patient_id
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid authorization header format")
    except Exception as e:
        logger.error(f"Token verification error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")


def appointment_belongs_to_patient(patient_id: int, appointment_id: int) -> bool:
    """Check whether the appointment belongs to the authenticated patient."""
    appointments = get_patient_appointments(patient_id, include_cancelled=True)
    return any(int(appointment.get("appointment_id") or 0) == int(appointment_id) for appointment in appointments)

# =====================================================
# AUTHENTICATION ENDPOINTS
# =====================================================

@app.get("/")
def home() -> Dict[str, str]:
    """Health check endpoint"""
    return {"message": "HealthAssist AI Backend Running"}


@app.post("/auth/login")
def login(credentials: Dict[str, str]) -> Dict[str, Any]:
    """Patient login endpoint"""
    try:
        email = credentials.get("email", "").strip()
        password = credentials.get("password", "")
        
        if not email or not password:
            raise HTTPException(status_code=400, detail="Email and password required")
        
        # Authenticate patient
        patient = authenticate_patient(email, password)
        
        if not patient:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Create JWT token
        access_token = create_access_token(data={"sub": str(patient["patient_id"])})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "patient": patient
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Login failed")


@app.post("/auth/signup")
def signup(data: Dict[str, str]) -> Dict[str, Any]:
    """Patient registration endpoint"""
    try:
        email = data.get("email", "").strip()
        password = data.get("password", "")
        full_name = data.get("full_name", "").strip()
        phone = data.get("phone", "").strip()
        
        # Validation
        if not all([email, password, full_name, phone]):
            raise HTTPException(status_code=400, detail="All fields are required")
        
        if len(password) < 6:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
        
        if "@" not in email:
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Create patient
        result = create_patient(email, password, full_name, phone)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        # Create JWT token
        access_token = create_access_token(data={"sub": str(result["patient_id"])})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "patient": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed")


# =====================================================
# PROTECTED ENDPOINTS
# =====================================================

@app.post("/chat")
async def chat(
    data: Dict[str, Any],
    patient_id: int = Depends(get_patient_id_from_token)
) -> Dict[str, Any]:
    """Handle chat messages for authenticated patient"""
    try:
        user_message = data.get("message")
        
        # Input validation
        if not user_message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        if not isinstance(user_message, str):
            raise HTTPException(status_code=400, detail="Message must be a string")
        
        if len(user_message) > 5000:
            raise HTTPException(status_code=400, detail="Message too long (max 5000 characters)")
        
        user_message = user_message.strip()
        
        if len(user_message) == 0:
            raise HTTPException(status_code=400, detail="Message cannot be empty or whitespace only")
        
        # Pass patient_id to chat handler
        medical_profile = data.get("medical_profile")
        response = await handle_chat(user_message, patient_id, medical_profile)
        
        return {"response": response}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return {"error": "Server error processing message"}


@app.post("/chat/reset")
def reset_chat(patient_id: int = Depends(get_patient_id_from_token)) -> Dict[str, str]:
    """Reset chat session for authenticated patient."""
    try:
        clear_session(f"patient_{patient_id}")
        return {"message": "Chat reset successfully"}
    except Exception as e:
        logger.error(f"Chat reset error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to reset chat")


@app.get("/patient/profile")
def get_profile(patient_id: int = Depends(get_patient_id_from_token)) -> Dict[str, Any]:
    """Get authenticated patient's profile"""
    try:
        patient = get_patient_by_id(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return {"patient": patient}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving patient profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve profile")


@app.put("/patient/profile")
def update_profile(
    data: Dict[str, str],
    patient_id: int = Depends(get_patient_id_from_token),
) -> Dict[str, Any]:
    """Update authenticated patient's profile."""
    try:
        full_name = data.get("full_name", "").strip()
        email = data.get("email", "").strip()
        phone = data.get("phone", "").strip()

        if not all([full_name, email, phone]):
            raise HTTPException(status_code=400, detail="Full name, email, and phone are required")

        if "@" not in email:
            raise HTTPException(status_code=400, detail="Invalid email format")

        result = update_patient_profile(patient_id, full_name, email, phone)

        if not result:
            raise HTTPException(status_code=404, detail="Patient not found")

        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        return {"patient": result, "message": "Profile updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating patient profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update profile")


@app.get("/doctors")
def doctors() -> Dict[str, Any]:
    """Get all doctors (public endpoint)"""
    try:
        result = get_all_doctors()
        return {"doctors": result}
    except Exception as e:
        logger.error(f"Error retrieving doctors: {str(e)}")
        return {"error": "Failed to retrieve doctors"}


@app.get("/doctors/{doctor_id}/availability")
def doctor_availability(
    doctor_id: int,
    appointment_date: str,
    patient_id: int = Depends(get_patient_id_from_token),
) -> Dict[str, Any]:
    """Get available slots for a doctor on a given date."""
    try:
        if doctor_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid doctor ID")

        parsed_date = parse_date(appointment_date)
        slot_status = get_doctor_slot_status(doctor_id, parsed_date)
        return {
            "doctor_id": doctor_id,
            "date": str(parsed_date),
            "slots": slot_status.get("available_slots", []),
            "all_slots": slot_status.get("all_slots", []),
            "is_available_day": bool(slot_status.get("is_available_day")),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving doctor availability: {str(e)}")
        return {"error": "Failed to retrieve availability"}


@app.get("/appointments")
def view_appointments(patient_id: int = Depends(get_patient_id_from_token)) -> Dict[str, Any]:
    """Get appointments for authenticated patient"""
    try:
        if patient_id <= 0:
            raise HTTPException(status_code=400, detail="Invalid patient ID")
        
        appointments = get_patient_appointments(patient_id)
        return {"appointments": appointments}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving appointments: {str(e)}")
        return {"error": "Failed to retrieve appointments"}


@app.post("/appointments/book")
def book_appointment_endpoint(
    data: Dict[str, Any],
    patient_id: int = Depends(get_patient_id_from_token)
) -> Dict[str, Any]:
    """Book a new appointment for authenticated patient"""
    try:
        doctor_id = data.get("doctor_id")
        appointment_date = data.get("appointment_date")
        appointment_time = data.get("appointment_time")
        
        if not all([doctor_id, appointment_date, appointment_time]):
            raise HTTPException(status_code=400, detail="Missing required fields")
        
        # Parse date and time
        appointment_date_obj = parse_date(appointment_date)
        standardized_time = parse_time(appointment_time)
        
        # Book appointment (patient_id from JWT)
        result = book_appointment(patient_id, doctor_id, appointment_date_obj, standardized_time)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error booking appointment: {str(e)}")
        return {"error": "Failed to book appointment"}


@app.post("/appointments/cancel")
def cancel_appointment_endpoint(
    data: Dict[str, Any],
    patient_id: int = Depends(get_patient_id_from_token)
) -> Dict[str, Any]:
    """Cancel an appointment"""
    try:
        appointment_id = data.get("appointment_id")
        
        if not appointment_id:
            raise HTTPException(status_code=400, detail="Missing appointment_id")
        
        if not appointment_belongs_to_patient(patient_id, appointment_id):
            raise HTTPException(status_code=404, detail="Appointment not found for this patient")

        result = cancel_appointment(appointment_id)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling appointment: {str(e)}")
        return {"error": "Failed to cancel appointment"}


@app.post("/appointments/reschedule")
def reschedule_appointment_endpoint(
    data: Dict[str, Any],
    patient_id: int = Depends(get_patient_id_from_token)
) -> Dict[str, Any]:
    """Reschedule an appointment"""
    try:
        appointment_id = data.get("appointment_id")
        new_date = data.get("new_date")
        new_time = data.get("new_time")
        
        if not all([appointment_id, new_date, new_time]):
            raise HTTPException(status_code=400, detail="Missing required fields")

        if not appointment_belongs_to_patient(patient_id, appointment_id):
            raise HTTPException(status_code=404, detail="Appointment not found for this patient")
        
        # Parse new date and time
        new_date_obj = parse_date(new_date)
        standardized_time = parse_time(new_time)
        
        # TODO: Verify appointment belongs to this patient before rescheduling
        result = reschedule_appointment(appointment_id, new_date_obj, standardized_time)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error rescheduling appointment: {str(e)}")
        return {"error": "Failed to reschedule appointment"}
