import ast
import json
import re
from typing import Any, Dict


STRUCTURED_RESPONSE_TYPES = {
    "doctor_search",
    "specialty_search",
    "doctor_availability",
    "next_doctor_availability",
    "appointment_booked",
    "appointment_list",
    "appointment_rescheduled",
    "slot_unavailable",
    "appointment_cancelled",
    "error",
}


def _parse_structured_response(candidate: str) -> Dict[str, Any] | None:
    if not (candidate.startswith("{") and candidate.endswith("}")):
        return None

    response_data = None
    try:
        response_data = json.loads(candidate)
    except json.JSONDecodeError:
        try:
            response_data = ast.literal_eval(candidate)
        except (ValueError, SyntaxError):
            return None

    if not isinstance(response_data, dict):
        return None

    response_type = response_data.get("type")
    if response_type not in STRUCTURED_RESPONSE_TYPES:
        return None

    return response_data


def format_response_to_natural_language(response: str) -> str:
    """Convert structured agent responses into user-friendly text."""
    candidate = _strip_internal_tool_markup(response).strip()
    response_data = _parse_structured_response(candidate)
    if response_data is None:
        return candidate

    response_type = response_data.get("type")

    if response_type == "doctor_search":
        return format_doctor_search(response_data)
    if response_type == "specialty_search":
        return format_specialty_search(response_data)
    if response_type == "doctor_availability":
        return format_doctor_availability(response_data)
    if response_type == "next_doctor_availability":
        return format_next_doctor_availability(response_data)
    if response_type == "appointment_booked":
        return format_appointment_booked(response_data)
    if response_type == "appointment_list":
        return format_appointment_list(response_data)
    if response_type == "appointment_rescheduled":
        return format_appointment_rescheduled(response_data)
    if response_type == "slot_unavailable":
        return format_slot_unavailable(response_data)
    if response_type == "appointment_cancelled":
        return format_appointment_cancelled(response_data)
    if response_type == "error":
        return format_error(response_data)
    return candidate


def _strip_internal_tool_markup(response: str) -> str:
    cleaned = str(response or "")
    cleaned = re.sub(
        r"<function=[^>]+>\s*\{.*?\}\s*</function>",
        "",
        cleaned,
        flags=re.IGNORECASE | re.DOTALL,
    )
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def format_doctor_search(data: Dict[str, Any]) -> str:
    if not data.get("found"):
        return "I couldn't match that doctor name. If you want, try the full name or tell me the specialty instead."

    return (
        f"I found Dr. {data.get('name', 'Unknown')}, a "
        f"{data.get('specialty', 'General')} specialist at "
        f"{data.get('hospital', 'Unknown Hospital')}. "
        "Do you want me to check availability or help you book an appointment?"
    )


def format_specialty_search(data: Dict[str, Any]) -> str:
    if not data.get("found"):
        return "I couldn't find any doctors for that specialty. You can try another specialty or name a doctor directly."

    doctors = data.get("doctors", [])
    if not doctors:
        return "No doctors found for that specialty."

    response = f"I found {len(doctors)} matching doctor(s):\n\n"
    for index, doctor in enumerate(doctors, 1):
        response += (
            f"{index}. Dr. {doctor.get('name', 'Unknown')} - "
            f"{doctor.get('specialty', 'General')} at "
            f"{doctor.get('hospital', 'Unknown Hospital')}\n"
        )
    response += "\nTell me which doctor you want, and I can check availability or help you book."
    return response.strip()


def format_doctor_availability(data: Dict[str, Any]) -> str:
    date = data.get("date", "the requested date")
    if not data.get("available"):
        message = data.get("message")
        if message:
            return f"{message} The date you asked for was {date}. If you want, I can check another date for the same doctor."
        return f"This doctor is not available on {date}. If you want, I can check another date for you."

    slots = data.get("slots", [])
    if not slots:
        return f"No available slots on {date}. Would you like to try a different date?"

    response = f"Here are the available slots on {date}:\n\n"
    for index, slot in enumerate(slots, 1):
        response += f"{index}. {slot}\n"
    response += "\nWhich time works for you?"
    return response.strip()


def format_next_doctor_availability(data: Dict[str, Any]) -> str:
    if not data.get("found"):
        return data.get("message", "I couldn't find a nearby available date right now.")

    date = data.get("date", "the next available date")
    slots = data.get("slots", [])
    if not slots:
        return f"The next available date is {date}. I can help you check times for that day."

    response = f"The next available date is {date}. The available time slots are:\n\n"
    for index, slot in enumerate(slots, 1):
        response += f"{index}. {slot}\n"
    response += "\nWould you like to book one of these times?"
    return response.strip()


def format_appointment_booked(data: Dict[str, Any]) -> str:
    message = data.get("message", "Appointment booked successfully")
    date = data.get("date", "")
    time = data.get("time", "")

    if "already booked" in message.lower():
        return format_slot_unavailable(data)

    if date and time:
        return (
            "Your appointment is booked.\n\n"
            f"Date: {date}\n"
            f"Time: {time}\n\n"
            "Please arrive 10 minutes early and bring your medical documents."
        )

    return message


def format_appointment_list(data: Dict[str, Any]) -> str:
    appointments = data.get("appointments", [])
    if not appointments:
        return "You don't have any upcoming appointments right now. If you want, I can help you book one."

    response = f"Here are your {len(appointments)} appointment(s):\n\n"
    for index, appointment in enumerate(appointments, 1):
        response += f"{index}. Dr. {appointment.get('doctor_name', 'Unknown')} ({appointment.get('specialty', 'General')})\n"
        response += f"   Appointment ID: {appointment.get('appointment_id', 'N/A')}\n"
        response += f"   Date: {appointment.get('appointment_date', 'N/A')}\n"
        response += f"   Time: {appointment.get('appointment_time', 'N/A')}\n"
        response += f"   Status: {appointment.get('status', 'Booked')}\n"
        response += f"   Location: {appointment.get('hospital', 'Unknown Hospital')}\n\n"
    response += "If you want, I can help you reschedule or cancel one of these appointments."
    return response.strip()


def format_appointment_rescheduled(data: Dict[str, Any]) -> str:
    message = data.get("message", "Appointment rescheduled successfully")
    date = data.get("date", "")
    time = data.get("time", "")

    if "already booked" in message.lower():
        return format_slot_unavailable(data)

    if "already booked for that date and time" in message.lower():
        return message

    if date and time:
        return (
            "Your appointment has been rescheduled.\n\n"
            f"New Date: {date}\n"
            f"New Time: {time}\n\n"
            "The old appointment has been marked as cancelled and the new appointment is saved."
        )

    return message


def format_slot_unavailable(data: Dict[str, Any]) -> str:
    message = data.get("message", "That time slot is not available")
    date = data.get("date", "")
    time = data.get("time", "")

    lowered = message.lower()
    if "already booked" in lowered and date and time:
        return f"That slot is already taken on {date} at {time}. Please choose a different time or date."
    if "actual available consultation slots" in lowered:
        if date:
            return f"That time is not one of this doctor's consultation slots on {date}. Please choose one of the available times for that date."
        return "That time is not one of this doctor's consultation slots. Please choose one of the available times."
    if "future time" in lowered:
        return "That time has already passed for today. Please choose a future time."

    response = message
    if date and time:
        response += f" The requested slot was {date} at {time}."
    response += " Would you like to try a different time or date?"
    return response


def format_appointment_cancelled(data: Dict[str, Any]) -> str:
    message = data.get("message", "Appointment cancelled successfully")
    return f"{message}\n\nIt has been removed from your schedule."


def format_error(data: Dict[str, Any]) -> str:
    message = data.get("message", "An error occurred")
    lowered = message.lower()

    if "not available on the selected date" in lowered:
        return f"{message} If you want, I can check another date for the same doctor."
    if "actual available consultation slots" in lowered:
        return f"{message} Please pick one of the doctor's real slots for that day."
    if "future time" in lowered:
        return f"{message} Please choose a later time."
    if "today or a future date" in lowered:
        return "That date has already passed. Please choose today or an upcoming date for the appointment."
    if "patient id not found" in lowered:
        return "I couldn't identify the logged-in patient for this request. Please log in again and try once more."
    if "database error" in lowered:
        return f"{message} Please try again in a moment."

    return f"{message} Please try again."
