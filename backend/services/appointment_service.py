from database.db import get_connection
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional
import logging
from utils.date_parser import parse_time

logger = logging.getLogger(__name__)


def _normalize_slot(slot: str) -> str:
    value = str(slot or "").strip()
    if not value:
        return ""
    return parse_time(value)


def _slot_sort_key(slot: str) -> datetime:
    try:
        return datetime.strptime(_normalize_slot(slot), "%I:%M %p")
    except ValueError:
        return datetime.max


def _is_past_slot_for_date(appointment_date: date, slot: str) -> bool:
    if appointment_date != date.today():
        return False

    normalized_slot = _normalize_slot(slot)
    if not normalized_slot:
        return False

    try:
        slot_time = datetime.strptime(normalized_slot, "%I:%M %p").time()
    except ValueError:
        return False

    return datetime.combine(appointment_date, slot_time) <= datetime.now()


def _parse_csv_values(raw_value: Any) -> List[str]:
    if raw_value is None:
        return []

    parts = [part.strip() for part in str(raw_value).split(",")]
    return [part for part in parts if part]


def _normalize_day_name(day_name: str) -> str:
    return str(day_name or "").strip()[:3].title()


def _get_doctor_schedule(cursor: Any, doctor_id: int) -> Optional[Dict[str, Any]]:
    cursor.execute(
        """
        SELECT doctor_id, available_days, available_slots
        FROM doctors
        WHERE doctor_id=%s
        LIMIT 1
        """,
        (doctor_id,),
    )
    doctor = cursor.fetchone()
    if not doctor:
        return None

    available_days = [_normalize_day_name(day) for day in _parse_csv_values(doctor.get("available_days"))]

    seen_slots = set()
    available_slots: List[str] = []
    for slot in _parse_csv_values(doctor.get("available_slots")):
        normalized = _normalize_slot(slot)
        if not normalized or normalized in seen_slots:
            continue
        seen_slots.add(normalized)
        available_slots.append(normalized)

    available_slots.sort(key=_slot_sort_key)

    return {
        "doctor_id": doctor["doctor_id"],
        "available_days": available_days,
        "available_slots": available_slots,
    }


def get_doctor_slot_status(doctor_id: int, appointment_date: date) -> Dict[str, Any]:
    """Return doctor-configured slots and currently available slots for a specific date."""
    try:
        if _is_past_date(appointment_date):
            return {
                "doctor_id": doctor_id,
                "appointment_date": str(appointment_date),
                "all_slots": [],
                "available_slots": [],
                "is_available_day": False,
            }

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        schedule = _get_doctor_schedule(cursor, doctor_id)
        if not schedule:
            cursor.close()
            conn.close()
            return {
                "doctor_id": doctor_id,
                "appointment_date": str(appointment_date),
                "all_slots": [],
                "available_slots": [],
                "is_available_day": False,
            }

        all_slots = [
            slot for slot in schedule["available_slots"]
            if not _is_past_slot_for_date(appointment_date, slot)
        ]
        is_available_day = appointment_date.strftime("%a") in schedule["available_days"]

        if not all_slots or not is_available_day:
            cursor.close()
            conn.close()
            return {
                "doctor_id": doctor_id,
                "appointment_date": str(appointment_date),
                "all_slots": all_slots,
                "available_slots": [],
                "is_available_day": is_available_day,
            }

        cursor.execute(
            """
            SELECT appointment_time
            FROM appointments
            WHERE doctor_id=%s
            AND appointment_date=%s
            AND status='Booked'
            """,
            (doctor_id, appointment_date),
        )
        booked = cursor.fetchall()

        booked_slots = {_normalize_slot(item.get("appointment_time")) for item in booked if item.get("appointment_time")}
        available_slots = [slot for slot in all_slots if slot not in booked_slots]

        cursor.close()
        conn.close()

        return {
            "doctor_id": doctor_id,
            "appointment_date": str(appointment_date),
            "all_slots": all_slots,
            "available_slots": available_slots,
            "is_available_day": is_available_day,
        }

    except Exception as e:
        logger.error(f"Error retrieving doctor slot status: {str(e)}")
        return {
            "doctor_id": doctor_id,
            "appointment_date": str(appointment_date),
            "all_slots": [],
            "available_slots": [],
            "is_available_day": False,
        }


def get_next_doctor_availability(
    doctor_id: int,
    start_date: date,
    *,
    max_days_to_check: int = 45,
) -> Dict[str, Any]:
    """Return the nearest upcoming date with at least one available slot."""
    try:
        effective_start = max(start_date, date.today())

        for offset in range(0, max_days_to_check + 1):
            candidate_date = effective_start + timedelta(days=offset)
            slot_status = get_doctor_slot_status(doctor_id, candidate_date)
            available_slots = slot_status.get("available_slots") or []
            if available_slots:
                return {
                    "found": True,
                    "date": str(candidate_date),
                    "slots": available_slots,
                }

        return {
            "found": False,
            "message": "No upcoming available date was found in the current search window.",
        }
    except Exception as e:
        logger.error(f"Error finding next doctor availability: {str(e)}")
        return {
            "found": False,
            "message": "Unable to find the next available date right now.",
        }


def _is_past_date(target_date: date) -> bool:
    return target_date < date.today()


def _appointment_sort_key(appointment: Dict[str, Any]) -> datetime:
    appointment_date = str(appointment.get("appointment_date", "")).strip()
    appointment_time = str(appointment.get("appointment_time", "")).strip().upper()

    try:
        return datetime.strptime(f"{appointment_date} {appointment_time}", "%Y-%m-%d %I:%M %p")
    except ValueError:
        return datetime.max


def _is_past_appointment(appointment: Dict[str, Any]) -> bool:
    return _appointment_sort_key(appointment) < datetime.now()


def _find_booked_slot(cursor: Any, doctor_id: int, appointment_date: date, appointment_time: str) -> Optional[Dict[str, Any]]:
    cursor.execute(
        """
        SELECT appointment_id, patient_id, status
        FROM appointments
        WHERE doctor_id=%s
        AND appointment_date=%s
        AND appointment_time=%s
        AND status='Booked'
        ORDER BY appointment_id DESC
        LIMIT 1
        """,
        (doctor_id, appointment_date, appointment_time),
    )
    return cursor.fetchone()


def _find_reusable_cancelled_slot(cursor: Any, doctor_id: int, appointment_date: date, appointment_time: str) -> Optional[Dict[str, Any]]:
    cursor.execute(
        """
        SELECT appointment_id
        FROM appointments
        WHERE doctor_id=%s
        AND appointment_date=%s
        AND appointment_time=%s
        AND status='Cancelled'
        ORDER BY appointment_id DESC
        LIMIT 1
        """,
        (doctor_id, appointment_date, appointment_time),
    )
    return cursor.fetchone()


def _reserve_slot(
    cursor: Any,
    patient_id: int,
    doctor_id: int,
    appointment_date: date,
    appointment_time: str,
) -> Dict[str, Any]:
    booked_slot = _find_booked_slot(cursor, doctor_id, appointment_date, appointment_time)
    if booked_slot:
        return {
            "success": False,
            "code": "slot_unavailable",
            "message": "This slot is already booked. Please choose another time.",
        }

    reusable_slot = _find_reusable_cancelled_slot(cursor, doctor_id, appointment_date, appointment_time)
    if reusable_slot:
        cursor.execute(
            """
            UPDATE appointments
            SET patient_id=%s, status='Booked'
            WHERE appointment_id=%s
            """,
            (patient_id, reusable_slot["appointment_id"]),
        )
        return {
            "success": True,
            "message": "Appointment booked successfully.",
            "appointment_id": reusable_slot["appointment_id"],
        }

    cursor.execute(
        """
        INSERT INTO appointments
        (patient_id, doctor_id, appointment_date, appointment_time, status)
        VALUES (%s, %s, %s, %s, 'Booked')
        """,
        (patient_id, doctor_id, appointment_date, appointment_time),
    )
    return {
        "success": True,
        "message": "Appointment booked successfully.",
        "appointment_id": cursor.lastrowid,
    }


def book_appointment(patient_id: int, doctor_id: int, appointment_date: date, appointment_time: str) -> Dict[str, Any]:
    """Book a new appointment for a patient"""
    try:
        if _is_past_date(appointment_date):
            return {
                "success": False,
                "code": "past_date",
                "message": "Appointments can only be booked for today or a future date.",
            }

        standardized_time = _normalize_slot(appointment_time)
        slot_status = get_doctor_slot_status(doctor_id, appointment_date)

        if not slot_status.get("all_slots"):
            return {
                "success": False,
                "code": "doctor_unavailable",
                "message": "This doctor does not have any configured slots for the selected date.",
            }

        if not slot_status.get("is_available_day"):
            return {
                "success": False,
                "code": "doctor_unavailable",
                "message": "This doctor is not available on the selected date. Please choose another day.",
            }

        if standardized_time not in slot_status.get("all_slots", []):
            if _is_past_slot_for_date(appointment_date, standardized_time):
                return {
                    "success": False,
                    "code": "past_time",
                    "message": "Please choose a future time for today's appointment.",
                }
            return {
                "success": False,
                "code": "invalid_slot",
                "message": "Please choose one of the doctor's actual available consultation slots.",
            }

        if standardized_time not in slot_status.get("available_slots", []):
            return {
                "success": False,
                "code": "slot_unavailable",
                "message": "This slot is already booked. Please choose another time.",
            }

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        result = _reserve_slot(cursor, patient_id, doctor_id, appointment_date, standardized_time)
        conn.commit()
        cursor.close()
        conn.close()
        return result
    
    except Exception as e:
        logger.error(f"Error booking appointment: {str(e)}")
        return {"success": False, "code": "error", "message": "Failed to book appointment. Please try again."}


def get_patient_appointments(patient_id: int, include_cancelled: bool = False) -> List[Dict[str, Any]]:
    """Get appointments for a specific patient."""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT a.appointment_id,
               a.doctor_id,
               DATE_FORMAT(a.appointment_date, '%Y-%m-%d') AS appointment_date,
               a.appointment_time,
               a.status,
               d.name AS doctor_name,
               d.specialty,
               d.hospital
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.doctor_id
        WHERE a.patient_id = %s
        """
        params: list[Any] = [patient_id]

        if not include_cancelled:
            query += "\n        AND a.status = %s"
            params.append("Booked")

        query += "\n        ORDER BY a.appointment_date, a.appointment_time"

        cursor.execute(query, tuple(params))

        results = cursor.fetchall()

        cursor.close()
        conn.close()

        if not include_cancelled:
            results = [appointment for appointment in results if not _is_past_appointment(appointment)]
            results.sort(key=_appointment_sort_key)

        return results
    
    except Exception as e:
        logger.error(f"Error retrieving patient appointments: {str(e)}")
        return []


def reschedule_appointment(appointment_id: int, new_date: date, new_time: str) -> Dict[str, Any]:
    """Cancel the old booked appointment and create/reuse a new booked slot."""
    try:
        if _is_past_date(new_date):
            return {
                "success": False,
                "code": "past_date",
                "message": "Appointments can only be rescheduled to today or a future date.",
            }

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT appointment_id, patient_id, doctor_id, appointment_date, appointment_time, status
            FROM appointments
            WHERE appointment_id=%s
            """,
            (appointment_id,)
        )

        appointment = cursor.fetchone()

        if not appointment:
            cursor.close()
            conn.close()

            return {"success": False, "code": "not_found", "message": "Appointment not found."}

        if str(appointment.get("status", "")).strip().lower() != "booked":
            cursor.close()
            conn.close()
            return {"success": False, "code": "invalid_status", "message": "Only booked appointments can be rescheduled."}

        old_date = appointment["appointment_date"]
        old_time = appointment["appointment_time"]
        doctor_id = appointment["doctor_id"]
        patient_id = appointment["patient_id"]
        standardized_time = _normalize_slot(new_time)

        if old_date == new_date and _normalize_slot(old_time) == standardized_time:
            cursor.close()
            conn.close()
            return {
                "success": False,
                "code": "same_slot",
                "message": "This appointment is already booked for that date and time.",
            }

        slot_status = get_doctor_slot_status(doctor_id, new_date)
        if not slot_status.get("all_slots"):
            cursor.close()
            conn.close()
            return {
                "success": False,
                "code": "doctor_unavailable",
                "message": "This doctor does not have any configured slots for the selected date.",
            }

        if not slot_status.get("is_available_day"):
            cursor.close()
            conn.close()
            return {
                "success": False,
                "code": "doctor_unavailable",
                "message": "This doctor is not available on the selected date. Please choose another day.",
            }

        if standardized_time not in slot_status.get("all_slots", []):
            if _is_past_slot_for_date(new_date, standardized_time):
                cursor.close()
                conn.close()
                return {
                    "success": False,
                    "code": "past_time",
                    "message": "Please choose a future time for today's appointment.",
                }
            cursor.close()
            conn.close()
            return {
                "success": False,
                "code": "invalid_slot",
                "message": "Please choose one of the doctor's actual available consultation slots.",
            }

        if standardized_time not in slot_status.get("available_slots", []):
            cursor.close()
            conn.close()
            return {
                "success": False,
                "code": "slot_unavailable",
                "message": "This slot is already booked. Please choose another time.",
            }

        slot_result = _reserve_slot(cursor, patient_id, doctor_id, new_date, standardized_time)
        if not slot_result.get("success"):
            cursor.close()
            conn.close()
            return slot_result

        cursor.execute(
            """
            UPDATE appointments
            SET status='Cancelled'
            WHERE appointment_id=%s
            """,
            (appointment_id,),
        )

        conn.commit()

        cursor.close()
        conn.close()

        return {
            "success": True,
            "message": "Appointment rescheduled successfully.",
            "old_appointment_id": appointment_id,
            "new_appointment_id": slot_result.get("appointment_id"),
        }
    
    except Exception as e:
        logger.error(f"Error rescheduling appointment: {str(e)}")
        return {"success": False, "code": "error", "message": "Failed to reschedule appointment."}


def cancel_appointment(appointment_id: int) -> Dict[str, Any]:
    """Cancel an existing appointment"""
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        UPDATE appointments
        SET status='Cancelled'
        WHERE appointment_id=%s
        """

        cursor.execute(query, (appointment_id,))

        conn.commit()

        cursor.close()
        conn.close()

        return {"success": True, "message": "Appointment cancelled successfully."}
    
    except Exception as e:
        logger.error(f"Error cancelling appointment: {str(e)}")
        return {"success": False, "code": "error", "message": "Failed to cancel appointment."}


def get_doctor_availability(doctor_id: int, appointment_date: date) -> List[str]:
    """Get available time slots for a doctor on a specific date"""
    try:
        slot_status = get_doctor_slot_status(doctor_id, appointment_date)
        return slot_status.get("available_slots", [])
    
    except Exception as e:
        logger.error(f"Error retrieving doctor availability: {str(e)}")
        return []
