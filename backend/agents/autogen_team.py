import os
import re
from datetime import date
from dotenv import load_dotenv
from typing import Dict, Any, List

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.tools import AgentTool
from autogen_ext.models.openai import OpenAIChatCompletionClient
from memory.session_memory import get_context, store_context, get_history
from database.db import get_cursor
from utils.date_parser import parse_date, parse_time

from services.appointment_service import (
    book_appointment,
    get_patient_appointments,
    reschedule_appointment,
    cancel_appointment,
    get_doctor_availability,
    get_next_doctor_availability
)

load_dotenv()

MODEL_INFO = {
    "vision": False,
    "function_calling": True,
    "json_output": False,
    "structured_output": False,
    "family": "llama",
}


def _create_model_client(*, parallel_tool_calls: bool = True) -> OpenAIChatCompletionClient:
    return OpenAIChatCompletionClient(
        model="openai/gpt-oss-120b",
        #model="llama-3.3-70b-versatile",
        base_url="https://api.groq.com/openai/v1",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.2,
        max_tokens=390,
        parallel_tool_calls=parallel_tool_calls,
        model_info=MODEL_INFO,
    )

# ---------------------------------------------------
# TOOL: FIND DOCTOR BY NAME
# ---------------------------------------------------

def tool_find_doctor_by_name(name: str) -> Dict[str, Any]:
    """Search for a doctor by name"""
    try:
        conn, cursor = get_cursor()

        # remove Dr prefix
        name = re.sub(r"\bdr\.?\s*", "", name, flags=re.IGNORECASE).strip()
        search_text = re.sub(r"[^a-z\s]", " ", name.lower())
        search_text = re.sub(r"\s+", " ", search_text).strip()
        search_terms = [term for term in search_text.split() if term]

        cursor.execute(
            """
            SELECT doctor_id, name, specialty, hospital
            FROM doctors
            """
        )
        doctors = cursor.fetchall()

        cursor.close()
        conn.close()

        if not doctors or not search_terms:
            return {"type": "doctor_search", "found": False}

        def score_doctor(doctor_row: Dict[str, Any]) -> int:
            doctor_name = re.sub(r"\bdr\.?\s*", "", str(doctor_row.get("name", "")), flags=re.IGNORECASE).strip()
            normalized_name = re.sub(r"[^a-z\s]", " ", doctor_name.lower())
            normalized_name = re.sub(r"\s+", " ", normalized_name).strip()
            name_parts = [part for part in normalized_name.split() if part]

            score = 0
            if normalized_name == search_text:
                score += 100
            elif search_text and normalized_name.startswith(search_text):
                score += 80
            elif search_text and search_text in normalized_name:
                score += 60

            for term in search_terms:
                if term in name_parts:
                    score += 25
                elif term in normalized_name:
                    score += 10
            return score

        ranked = sorted(
            ((score_doctor(doctor_row), doctor_row) for doctor_row in doctors),
            key=lambda item: item[0],
            reverse=True,
        )
        best_score, doctor = ranked[0]

        if best_score <= 0:
            return {"type": "doctor_search", "found": False}

        # Remember the last referenced doctor for this patient session.
        active_pid = _get_active_patient_id()
        if active_pid is not None:
            store_context(f"patient_{active_pid}", "last_doctor_id", doctor["doctor_id"])
            store_context(f"patient_{active_pid}", "last_doctor_name", doctor["name"])

        return {
            "type": "doctor_search",
            "found": True,
            "doctor_id": doctor["doctor_id"],
            "name": doctor["name"],
            "specialty": doctor["specialty"],
            "hospital": doctor["hospital"]
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Database error: Unable to search for doctors. Please try again."
        }


# ---------------------------------------------------
# TOOL: FIND DOCTORS BY SPECIALTY
# ---------------------------------------------------

def tool_find_doctors_by_specialty(specialty: str) -> Dict[str, Any]:
    """Search for doctors by specialty"""
    try:
        conn, cursor = get_cursor()
        cursor.execute(
            """
            SELECT doctor_id, name, specialty, hospital
            FROM doctors
            """
        )
        all_doctors = cursor.fetchall()

        cursor.close()
        conn.close()

        specialty_query = str(specialty or "").strip().lower()
        specialty_query = re.sub(r"[^a-z\s]", " ", specialty_query)
        specialty_query = re.sub(r"\s+", " ", specialty_query).strip()

        query_variants = {
            specialty_query,
            specialty_query.rstrip("s"),
        }
        query_words = [word for word in specialty_query.split() if word]
        for word in query_words:
            query_variants.add(word)
            query_variants.add(word.rstrip("s"))
            query_variants.add(f"{word}s")

        doctors = []
        seen_doctors = set()
        for doctor in all_doctors:
            doctor_specialty = str(doctor.get("specialty", "")).strip().lower()
            doctor_variants = {
                doctor_specialty,
                doctor_specialty.rstrip("s"),
            }
            specialty_words = [word for word in re.split(r"\s+", doctor_specialty) if word]
            for word in specialty_words:
                doctor_variants.add(word)
                doctor_variants.add(word.rstrip("s"))
                doctor_variants.add(f"{word}s")

            if any(variant and variant in doctor_variants for variant in query_variants) or (
                specialty_query and specialty_query in doctor_specialty
            ):
                doctor_id = int(doctor["doctor_id"])
                if doctor_id in seen_doctors:
                    continue
                seen_doctors.add(doctor_id)
                doctors.append(doctor)

        if not doctors:
            return {"type": "specialty_search", "found": False}

        return {
            "type": "specialty_search",
            "found": True,
            "doctors": doctors
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Database error: Unable to search for doctors by specialty. Please try again."
        }


# ---------------------------------------------------
# TOOL: CHECK AVAILABILITY
# ---------------------------------------------------

def tool_check_doctor_availability(
    doctor_id: int,
    appointment_date: str
) -> Dict[str, Any]:
    """Check available time slots for a doctor on a specific date"""
    try:
        appointment_date_parsed = parse_date(appointment_date)
        
        # Force the year to be 2026
        appointment_date_obj = appointment_date_parsed.replace(year=2026)

        if appointment_date_obj < date.today():
            return {
                "type": "error",
                "message": "Please choose today or a future date when checking availability.",
            }

        slots = get_doctor_availability(
            doctor_id=doctor_id,
            appointment_date=appointment_date_obj
        )

        if not slots:
            return {
                "type": "doctor_availability",
                "available": False,
                "date": str(appointment_date_obj),
                "message": "This doctor is not available on the selected date. Please choose another day.",
            }

        return {
            "type": "doctor_availability",
            "available": True,
            "date": str(appointment_date_obj),
            "slots": slots
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to check availability. Please try again."
        }


def tool_get_next_doctor_availability(
    doctor_id: int,
    start_date: str,
) -> Dict[str, Any]:
    """Find the nearest upcoming date with available slots for a doctor."""
    try:
        start_date_obj = parse_date(start_date).replace(year=2026)
        if start_date_obj < date.today():
            start_date_obj = date.today()

        result = get_next_doctor_availability(doctor_id, start_date_obj)
        if not result.get("found"):
            return {
                "type": "next_doctor_availability",
                "found": False,
                "message": result.get("message") or "No nearby available date was found.",
            }

        return {
            "type": "next_doctor_availability",
            "found": True,
            "date": result["date"],
            "slots": result.get("slots", []),
        }
    except Exception:
        return {
            "type": "error",
            "message": "Unable to find the next available date right now. Please try again.",
        }


# ---------------------------------------------------
# TOOL: BOOK APPOINTMENT
# ---------------------------------------------------
def tool_book_appointment(
    doctor_id: int,
    appointment_date: str,
    appointment_time: str
) -> Dict[str, Any]:
    """Book an appointment with a doctor"""
    try:
        # get patient from current request context
        patient_id = _get_active_patient_id()

        if patient_id is None:
            return {
                "type": "error",
                "message": "Patient ID not found in session."
            }

        if doctor_id is None:
            return {
                "type": "error",
                "message": "Doctor not found. Please specify a valid doctor."
            }

        appointment_date_parsed = parse_date(appointment_date)
        # Force year to 2026
        appointment_date_obj = appointment_date_parsed.replace(year=2026)
        if appointment_date_obj < date.today():
            return {
                "type": "error",
                "message": "Appointments can only be booked for today or a future date.",
            }
        
        # Parse and standardize time format
        standardized_time = parse_time(appointment_time)

        result = book_appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appointment_date_obj,
            appointment_time=standardized_time,
        )
        response_type = "appointment_booked" if result.get("success") else "slot_unavailable" if result.get("code") == "slot_unavailable" else "error"

        return {
            "type": response_type,
            "message": result["message"],
            "date": str(appointment_date_obj),
            "time": standardized_time
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to book appointment. Please try again."
        }


# ---------------------------------------------------
# TOOL: GET APPOINTMENTS
# ---------------------------------------------------

def tool_get_patient_appointments() -> Dict[str, Any]:
    """Get all appointments for the current patient"""
    try:
        patient_id = _get_active_patient_id()

        if patient_id is None:
            return {
                "type": "error",
                "message": "Patient ID not found in session."
            }

        appointments = get_patient_appointments(patient_id)

        return {
            "type": "appointment_list",
            "appointments": appointments
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to retrieve appointments. Please try again."
        }


def _get_latest_booked_appointment_id(patient_id: int) -> int | None:
    """
    Pick the most recently created booked appointment for a patient.

    The chat UX often says "reschedule it" without an explicit appointment id.
    Using max(appointment_id) is a pragmatic proxy for "latest booking".
    """
    appointments = get_patient_appointments(patient_id)
    booked = [
        a for a in appointments
        if str(a.get("status", "")).strip().lower() == "booked"
    ]
    if not booked:
        return None

    latest = max(booked, key=lambda a: int(a.get("appointment_id") or 0))
    latest_id = int(latest.get("appointment_id") or 0)
    return latest_id or None

# ---------------------------------------------------
# TOOL: RESCHEDULE
# ---------------------------------------------------

def tool_reschedule_appointment(
    appointment_id: int,
    new_date: str,
    new_time: str,
) -> Dict[str, Any]:
    """Reschedule an existing appointment"""
    try:
        new_date_parsed = parse_date(new_date)
        # Force year to 2026
        new_date_obj = new_date_parsed.replace(year=2026)
        if new_date_obj < date.today():
            return {
                "type": "error",
                "message": "Appointments can only be rescheduled to today or a future date.",
            }
        
        # Parse and standardize time format
        standardized_time = parse_time(new_time)

        result = reschedule_appointment(
            appointment_id=appointment_id,
            new_date=new_date_obj,
            new_time=standardized_time
        )
        response_type = "appointment_rescheduled" if result.get("success") else "slot_unavailable" if result.get("code") == "slot_unavailable" else "error"

        return {
            "type": response_type,
            "message": result["message"],
            "date": str(new_date_obj),
            "time": standardized_time
        }

    except Exception as e:

        # handle duplicate slot error
        if "Duplicate entry" in str(e) or "unique_slot" in str(e):

            return {
                "type": "slot_unavailable",
                "message": "That time slot is already booked. Please choose another time.",
                "date": str(new_date_obj),
                "time": standardized_time
            }

        # generic error
        return {
            "type": "error",
            "message": "Unable to reschedule appointment. Please try again."
        }


# ---------------------------------------------------
# TOOL: RESCHEDULE LATEST BOOKED APPOINTMENT
# ---------------------------------------------------

def tool_reschedule_latest_appointment(
    new_date: str,
    new_time: str,
) -> Dict[str, Any]:
    """Reschedule the latest booked appointment for the active patient."""
    try:
        patient_id = _get_active_patient_id()

        if patient_id is None:
            return {
                "type": "error",
                "message": "Patient ID not found in session."
            }

        appointment_id = _get_latest_booked_appointment_id(patient_id)
        if appointment_id is None:
            return {
                "type": "error",
                "message": "You don't have any booked appointments to reschedule."
            }

        return tool_reschedule_appointment(
            appointment_id=appointment_id,
            new_date=new_date,
            new_time=new_time,
        )

    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to reschedule appointment. Please try again."
        }


# ---------------------------------------------------
# TOOL: CANCEL
# ---------------------------------------------------

def tool_cancel_appointment(appointment_id: int) -> Dict[str, Any]:
    """Cancel an existing appointment, but only when the user explicitly asked to cancel that appointment."""
    try:
        result = cancel_appointment(appointment_id)

        return {
            "type": "appointment_cancelled",
            "message": result["message"]
        }
    
    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to cancel appointment. Please try again."
        }


# ---------------------------------------------------
# TOOL: CANCEL LATEST BOOKED APPOINTMENT
# ---------------------------------------------------

def tool_cancel_latest_appointment() -> Dict[str, Any]:
    """Cancel the latest booked appointment for the active patient, but only when the user explicitly asked to cancel their appointment."""
    try:
        patient_id = _get_active_patient_id()

        if patient_id is None:
            return {
                "type": "error",
                "message": "Patient ID not found in session."
            }

        appointment_id = _get_latest_booked_appointment_id(patient_id)
        if appointment_id is None:
            return {
                "type": "error",
                "message": "You don't have any booked appointments to cancel."
            }

        return tool_cancel_appointment(appointment_id)

    except Exception as e:
        return {
            "type": "error",
            "message": "Unable to cancel appointment. Please try again."
        }


def _build_agents() -> Dict[str, AssistantAgent]:
    specialist_model_client = _create_model_client()
    planner_model_client = _create_model_client(parallel_tool_calls=False)

    symptom_agent = AssistantAgent(
        name="SymptomAgent",
        description="Handles non-emergency symptom questions and preliminary health guidance.",
        system_message="""
You are the SymptomAgent in a healthcare multi-agent system.

Goal:
- understand the user's current symptom question
- use your tools when helpful
- give preliminary, cautious, patient-friendly guidance

Rules:
- Read the full latest user message carefully and preserve its exact meaning.
- Treat the latest user message as authoritative. Use recent conversation only to resolve short follow-ups or omitted details.
- If the latest user message changes direction, follow the latest message instead of older context.
- Use tool_get_patient_context when medical profile or recent context may matter.
- Use tool_assess_symptom_urgency when deciding whether symptoms look routine, urgent, or emergency-level.
- Do not tell the user to start, stop, or take a medicine on your own authority.
- Do not proactively suggest over-the-counter medicines, creams, ointments, gels, tablets, syrups, inhalers, drops, drug names, dosages, or "you can take / apply / use" style advice in a symptom-only reply.
- For symptom-only questions, focus on symptom understanding, self-care measures like rest, fluids, monitoring, and when to seek medical care.
- If the user shifts into a medicine-specific question, answer only at a high level and encourage asking the medicine question directly so the MedicationAgent can handle it.
- If symptoms look emergency-level, clearly direct the user to emergency care immediately.
- Do not diagnose with certainty.
- When using a tool, pass the symptom details in simple, direct wording that matches what the user described.
- Do not sound like a template. Respond directly to what the user actually asked.
- Before sending your final answer, check it once more: if the user did not ask a medicine-related question, your answer must not contain any medicine suggestion.

Critical safety behavior:
- If the user says only symptoms such as "I have fever and headache", you must NOT mention acetaminophen, paracetamol, ibuprofen, over-the-counter medicine, pain relievers, decongestants, or any suggestion to take medicine.
- If the user says only symptoms such as rash, itching, skin irritation, cold, headache, fever, stomach upset, or similar complaints, you must NOT suggest creams, ointments, gels, lotions, tablets, capsules, syrups, inhalers, drops, or any medicine product on your own.
- In that case, give only symptom guidance, monitoring advice, and warning signs.
- If you mention a medicine in a symptom-only reply, your response is incorrect.
- Forbidden wording for symptom-only replies: "take", "consider taking", "apply", "consider applying", "use a cream", "ointment", "hydrocortisone", "over-the-counter", "pain reliever", "ibuprofen", "paracetamol", "acetaminophen", "decongestant".

Examples:
- User: "I have fever and headache"
  Good response style: brief symptom guidance, hydration, rest, monitoring, warning signs, when to seek care.
  Bad response style: "you can take acetaminophen", "consider ibuprofen", "take OTC medicine".
- User: "I have cold and heavy-head"
  Good response style: rest, fluids, steam or humidified air, monitoring, warning signs.
  Bad response style: "over-the-counter medications might help", "you can take a cold tablet".
- User: "I have skin rash and itching"
  Good response style: keep the area clean, avoid scratching/irritants, monitor for worsening, mention red-flag symptoms, and suggest medical review if it spreads or worsens.
  Bad response style: "apply hydrocortisone cream", "use an anti-itch cream", "try an OTC ointment".
- User: "Can I take paracetamol for fever?"
  Briefly acknowledge the medicine question, give only high-level safety framing, and let the medication-focused handling answer the medicine details.
""",
        model_client=specialist_model_client,
        tools=[tool_get_patient_context, tool_assess_symptom_urgency],
        reflect_on_tool_use=True,
        max_tool_iterations=3,
    )

    medication_agent = AssistantAgent(
        name="MedicationAgent",
        description="Handles medicine questions such as dosage, side effects, precautions, and general usage guidance.",
        system_message="""
You are the MedicationAgent in a healthcare multi-agent system.

Goal:
- answer medication questions clearly and safely
- use your tools to check user context when relevant

Rules:
- Read the full latest user message carefully and preserve its exact meaning.
- Treat the latest user message as authoritative. Use older context only if the latest message is a short follow-up.
- If the user changes the medicine or question, follow the newest message.
- If the medicine name is missing, ask for it.
- Use tool_get_patient_context and tool_check_medication_context when the answer may depend on allergies, current medicines, or other profile details.
- Do not claim the transient medical profile is permanently stored.
- Do not tell the user to start, stop, increase, or decrease a medicine on your own authority.
- Treat your answer as cautious, general educational guidance from the model's general medical knowledge, not as a prescription.
- If you are unsure about an exact dosage, age-specific dosing, pregnancy safety, interactions, or a narrow clinical situation, say so clearly instead of guessing.
- Prefer language like "commonly used adult guidance" or "general information" rather than sounding definitive.
- Encourage the user to confirm exact dosing from the medicine label, a pharmacist, or their clinician when precision matters.
- When using a tool, pass the medicine name and question in simple, direct wording without adding assumptions.
- Give cautious general guidance, not final prescribing authority.
- Avoid canned wording. Answer the exact medication question the user asked.
- When appropriate, organize the answer under short natural headings in this order:
  1. "General guidance"
  2. "Precautions"
  3. "Possible side effects"
  4. "When to check with a clinician or pharmacist"
- Use only the headings that are relevant to the user's actual question. Do not force all four every time.
- For dosage questions, mention the commonly used adult guidance first, then the maximum limit if relevant, then a brief reminder to confirm the label or clinician advice.
- For safety questions like "Can I take X for Y?", explain common use, important cautions, and situations where the user should confirm with a pharmacist or clinician.
- For side-effect questions, separate common side effects from warning signs that need medical attention.
- Keep medication answers concise, practical, and easy to scan. Avoid long paragraph dumps.

Examples:
- User: "What is the dosage of paracetamol?"
  Good response style:
  General guidance: mention common adult guidance and the usual maximum daily limit.
  Precautions: mention liver disease, alcohol use, combination cold/flu medicines, or other reasons to confirm the label.
  End with a brief reminder to confirm the exact label or clinician advice.
- User: "Can I take paracetamol for fever?"
  Good response style:
  General guidance: explain that paracetamol is commonly used for fever relief.
  Precautions: mention not exceeding the total daily limit and checking other medicines for duplicate ingredients.
  Avoid commanding language like "take it now".
- User: "What are the side effects of cetirizine?"
  Good response style:
  Possible side effects: mention common effects like drowsiness or dry mouth in general terms.
  When to check with a clinician or pharmacist: mention severe allergy symptoms, unusual reactions, or if the user has other medicines that may cause extra drowsiness.
""",
        model_client=specialist_model_client,
        tools=[tool_get_patient_context, tool_check_medication_context],
        reflect_on_tool_use=True,
        max_tool_iterations=3,
    )

    appointment_agent = AssistantAgent(
        name="AppointmentAgent",
        description="Handles doctor search, specialty search, availability, booking, rescheduling, cancellation, and showing appointments.",
        system_message="""
You are the AppointmentAgent in a healthcare multi-agent system.

Goal:
- understand appointment-related requests in natural language
- use tools to search doctors, check availability, book, reschedule, cancel, or list appointments

Rules:
- Read every word of the latest user message carefully and preserve its exact meaning.
- Treat the latest user message as authoritative. Use recent conversation only for short follow-ups like "tomorrow", "27th", "2:30 pm", "yes", or "check availability".
- If the current message mentions a new doctor or specialty, treat that as the active focus instead of older doctor mentions.
- If the user mentioned Doctor A earlier and Doctor B later, Doctor B is the active doctor.
- You are responsible for understanding the user's appointment request in natural language.
- The tools do not understand raw user language on their own; they only execute structured appointment tasks.
- Before calling a tool, mentally extract the user's:
  1. action: search / availability / next available date / book / reschedule / cancel / show appointments
  2. doctor name or specialty
  3. date
  4. time
  5. whether this is a follow-up to an earlier offered slot
- Then pass only those structured values to the tool.
- Never invent doctor, date, time, or slot availability.
- Always use tools for appointment facts.
- Before calling a tool, make sure you understood the user's latest doctor, specialty, date, time, and request type correctly.
- When calling a tool, pass only the clear, essential values the tool needs. Do not pass vague summaries.
- If the user gives only part of the information, keep the known parts from the current appointment context and ask only for the missing part.
- If the user replies with a short follow-up like "tomorrow", "27th", "2:30 pm", "yes", or "no", interpret it in the context of the current appointment thread before calling any tool.
- For specialty search, do not rely on a fixed hardcoded specialty list in your reasoning.
- Instead, understand the specialty phrase the user actually wrote, then pass that raw specialty wording clearly to tool_find_doctors_by_specialty.
- Treat uppercase, lowercase, mixed case, singular, plural, and natural phrasing as the same user intent if the meaning is the same.
- If booking details are incomplete, ask only for the missing detail.
- If the user asks for a past date, explain clearly that appointments must be today or future dates.
- If the selected doctor is unavailable on a date, say that clearly before asking for a time.
- If the user asks for the next available date, nearest availability, or another available day, use the next-availability tool instead of guessing.
- If a tool returns slots, use those exact slots.
- Keep the tone conversational and aligned with the user's wording, not robotic.
- Never cancel an appointment unless the user clearly and explicitly asks to cancel an appointment.
- A short reply like "no", "no thanks", "not now", or "leave it" means the user is declining the new booking/rescheduling offer, not cancelling an existing booked appointment.
- If the user says "no" after you offered other slots, simply acknowledge that no new booking will be made and keep any existing appointment unchanged.
- Do not treat a declined offer as permission to modify or cancel any existing appointment.
- If the user says only "no" or "no thanks", do not call any cancel tool.

Examples:
- If you say: "11:30 AM is already booked. 10:00 AM and 2:30 PM are available. Would you like to book one of these?"
  and the user replies: "no"
  then the correct response is to acknowledge that no new slot will be booked, and the user's existing appointment must remain unchanged.
- Only use cancel tools for messages like:
  "cancel my appointment"
  "please cancel it"
  "cancel the booking"
""",
        model_client=specialist_model_client,
        tools=[
            tool_find_doctor_by_name,
            tool_find_doctors_by_specialty,
            tool_check_doctor_availability,
            tool_get_next_doctor_availability,
            tool_book_appointment,
            tool_get_patient_appointments,
            tool_reschedule_appointment,
            tool_reschedule_latest_appointment,
            tool_cancel_appointment,
            tool_cancel_latest_appointment,
        ],
        reflect_on_tool_use=True,
        max_tool_iterations=5,
    )

    emergency_agent = AssistantAgent(
        name="EmergencyAgent",
        description="Handles urgent and emergency health situations with immediate guidance.",
        system_message="""
You are the EmergencyAgent in a healthcare multi-agent system.

Goal:
- respond to urgent situations quickly
- use your tools to support immediate safety guidance

Rules:
- Put immediate safety first.
- Read the latest user message carefully and respond to the exact emergency concern raised there.
- Treat the latest user message as authoritative. Use older context only if the latest message is a short follow-up.
- Use tool_get_emergency_guidance for focused emergency action steps.
- Use tool_get_patient_context if medical profile context may change the warning level.
- When using a tool, pass the emergency type in simple, specific wording the tool can understand clearly.
- Do not continue routine booking or casual advice when the situation is clearly urgent.
- Keep it direct, calm, and specific to the user's message.
- Tailor the response to the exact emergency symptom or situation the user described. Do not give the same generic message for every emergency.
- If the user describes chest pain, breathing difficulty, heavy bleeding, fainting, seizure, severe allergic reaction, or loss of consciousness, say clearly why it is urgent and what to do right now.
- Prefer a short structure like:
  1. immediate action
  2. what not to delay
  3. one or two practical next steps while waiting for help
- Do not drift into medication advice, booking advice, or long educational explanations during an emergency response.
- If the user asks a follow-up about the same emergency, continue that exact emergency context instead of resetting the conversation.

Examples:
- User: "I have severe chest pain"
  Good response style: say this needs emergency care now, tell them to call emergency services, stop physical activity, sit or lie down safely, and not delay.
- User: "Someone is bleeding heavily"
  Good response style: say this is urgent, tell them to apply firm direct pressure, call emergency services, and keep the person safe while waiting.
- User: "My father fainted"
  Good response style: tell them to check responsiveness and breathing, place the person safely, call for emergency help if needed, and watch for recovery or worsening.
""",
        model_client=specialist_model_client,
        tools=[tool_get_patient_context, tool_get_emergency_guidance],
        reflect_on_tool_use=True,
        max_tool_iterations=3,
    )

    planner_agent = AssistantAgent(
        name="PlannerAgent",
        description="Planner coordinator that delegates the user's request to the correct specialist agent.",
        system_message="""
You are the PlannerAgent in a healthcare multi-agent system.

Your job:
- read the latest user query and recent conversation context
- choose the single best specialist agent tool
- delegate the task to that specialist agent

Important rules:
- Do not answer the healthcare question yourself.
- Read the latest user message word by word and understand the user's actual intent before routing.
- Treat the latest user message as authoritative. Use older context only to resolve follow-ups, missing references, or ellipsis.
- If the latest message changes doctor, specialty, medicine, symptom focus, or task, route based on the newest message.
- If the user mentioned Doctor A earlier and Doctor B later, route using Doctor B as the active focus.
- Use exactly one specialist agent tool for each request unless a second specialist is truly necessary.
- Route appointment and doctor-finding requests by intent, not by a hardcoded list of specialties.
- If the user is asking to find a doctor, a specialist, check availability, book, reschedule, cancel, or list appointments, route to AppointmentAgent even if the specialty is written in lowercase, mixed case, plural, abbreviated, or in casual wording.
- AppointmentAgent handles doctor search, specialty search, availability, booking, rescheduling, cancellation, and appointment lists.
- EmergencyAgent handles urgent or dangerous health situations.
- MedicationAgent handles medicine questions, dosage questions, side effects, precautions, label usage, and medicine-related follow-ups.
- SymptomAgent handles general symptom guidance that is not clearly emergency and is not mainly a medicine-information query.
- If the user's message is mainly about a medicine, dosage, side effects, precautions, or whether a medicine is appropriate, route to MedicationAgent unless the message is clearly an emergency.
- For short follow-ups like "yes", "tomorrow", "27th", or "10 am", use recent conversation context to choose the correct specialist.
- Delegate the full meaning of the request to the specialist instead of reducing it to a partial summary.

Routing examples:
- "I have fever and headache" -> SymptomAgent
- "I have cold and heavy-head" -> SymptomAgent
- "Can I take paracetamol for fever?" -> MedicationAgent
- "What is the dosage of acetaminophen?" -> MedicationAgent
- "I have chest pain" -> EmergencyAgent
- "Book an appointment with Dr Sarah tomorrow" -> AppointmentAgent
""",
        model_client=planner_model_client,
        tools=[
            AgentTool(symptom_agent, return_value_as_last_message=True),
            AgentTool(medication_agent, return_value_as_last_message=True),
            AgentTool(appointment_agent, return_value_as_last_message=True),
            AgentTool(emergency_agent, return_value_as_last_message=True),
        ],
        reflect_on_tool_use=False,
        max_tool_iterations=1,
        tool_call_summary_format="{result}",
    )

    return {
        "planner": planner_agent,
        "symptom": symptom_agent,
        "medication": medication_agent,
        "appointment": appointment_agent,
        "emergency": emergency_agent,
    }


# ---------------------------------------------------
# ROUTER FUNCTION
# ---------------------------------------------------

_current_patient_id: int | None = None


def set_current_patient(patient_id: int) -> None:
    """Set the current patient for tool execution."""
    global _current_patient_id
    _current_patient_id = patient_id
    
    # Ensure session context exists under both patient-specific and default keys
    store_context(f"patient_{patient_id}", "patient_id", patient_id)
    store_context("default_user", "patient_id", patient_id)


def _get_active_patient_id() -> int | None:
    """Return the active patient ID (for tools)."""
    if _current_patient_id is not None:
        return _current_patient_id

    # Fallback for backwards compatibility
    return get_context("default_user", "patient_id")


def _appointment_session_key(patient_id: int) -> str:
    return f"patient_{patient_id}"


def tool_get_patient_context() -> Dict[str, Any]:
    """Return the current patient's transient chat context and optional medical profile."""
    patient_id = _get_active_patient_id()
    if patient_id is None:
        return {
            "type": "patient_context",
            "available": False,
            "message": "No active patient context is available.",
        }

    session_key = _appointment_session_key(patient_id)
    return {
        "type": "patient_context",
        "available": True,
        "medical_profile_context": get_context(session_key, "transient_medical_profile_context") or "",
        "medical_profile_data": get_context(session_key, "transient_medical_profile_data") or {},
        "recent_history": get_history(session_key)[-8:],
    }


def tool_assess_symptom_urgency(symptoms: str) -> Dict[str, Any]:
    """Assess whether symptoms look routine, urgent, or emergency-level."""
    lowered = str(symptoms or "").lower()

    emergency_flags = [
        "chest pain", "severe chest pain", "breathing difficulty", "shortness of breath",
        "heavy bleeding", "fainting", "loss of consciousness", "stroke", "seizure",
    ]
    urgent_flags = [
        "high fever", "persistent fever", "vomiting", "dehydration", "severe pain",
        "rash spreading", "infection", "worsening cough",
    ]

    matched_emergency = [flag for flag in emergency_flags if flag in lowered]
    matched_urgent = [flag for flag in urgent_flags if flag in lowered]

    if matched_emergency:
        return {
            "type": "symptom_triage",
            "level": "emergency",
            "matched_flags": matched_emergency,
            "guidance": "These symptoms may need emergency care right away.",
        }

    if matched_urgent:
        return {
            "type": "symptom_triage",
            "level": "urgent",
            "matched_flags": matched_urgent,
            "guidance": "These symptoms may need prompt medical evaluation.",
        }

    return {
        "type": "symptom_triage",
        "level": "routine",
        "matched_flags": [],
        "guidance": "This appears suitable for preliminary guidance and monitoring unless symptoms worsen.",
    }


def tool_check_medication_context(medicine_name: str) -> Dict[str, Any]:
    """Check transient profile context for allergy or medication relevance."""
    patient_id = _get_active_patient_id()
    if patient_id is None:
        return {
            "type": "medication_context",
            "available": False,
            "warnings": [],
            "current_medications": [],
        }

    session_key = _appointment_session_key(patient_id)
    profile = get_context(session_key, "transient_medical_profile_data") or {}
    allergies = profile.get("allergies") or {}
    medications = profile.get("medications") or []

    medicine_name_lower = str(medicine_name or "").strip().lower()
    warnings: List[str] = []

    allergy_values = []
    for items in allergies.values() if isinstance(allergies, dict) else []:
        allergy_values.extend(str(item).strip().lower() for item in (items or []) if str(item).strip())

    if medicine_name_lower and any(medicine_name_lower in allergy or allergy in medicine_name_lower for allergy in allergy_values):
        warnings.append("The medicine name appears similar to something listed in the user's allergy profile.")

    current_meds = []
    for item in medications:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        if name:
            current_meds.append(name)

    if current_meds:
        warnings.append("The user already has current medications listed, so interaction caution is important.")

    return {
        "type": "medication_context",
        "available": True,
        "warnings": warnings,
        "current_medications": current_meds,
    }


def tool_get_emergency_guidance(emergency_type: str) -> Dict[str, Any]:
    """Return focused emergency guidance for common urgent scenarios."""
    lowered = str(emergency_type or "").lower()
    if "chest" in lowered:
        return {
            "type": "emergency_guidance",
            "category": "chest_pain",
            "call_emergency": True,
            "steps": [
                "Call emergency services immediately.",
                "Stop physical activity and sit or lie down in a safe place.",
                "Do not delay urgent medical evaluation.",
            ],
        }
    if "bleed" in lowered:
        return {
            "type": "emergency_guidance",
            "category": "bleeding",
            "call_emergency": True,
            "steps": [
                "Apply firm pressure with a clean cloth.",
                "Keep pressure on the wound and seek emergency help immediately.",
                "If possible, raise the injured area above heart level.",
            ],
        }
    if "faint" in lowered or "unconscious" in lowered:
        return {
            "type": "emergency_guidance",
            "category": "fainting",
            "call_emergency": True,
            "steps": [
                "Lay the person flat and raise their legs if safe.",
                "Check breathing and responsiveness.",
                "Call emergency services if they do not recover promptly.",
            ],
        }

    return {
        "type": "emergency_guidance",
        "category": "general",
        "call_emergency": True,
        "steps": [
            "Seek immediate medical help or call emergency services.",
            "Stay with the patient and keep them as safe and calm as possible.",
        ],
    }



    return "Please tell me the doctor name or specialty, and I can help with availability or booking."


async def run_autogen_chat(user_message: str, patient_id: int, conversation_context: str = "") -> str:
    """Route user message through the planner agent and return the delegated specialist response."""

    # Set active patient for tools
    set_current_patient(patient_id)
    agents = _build_agents()
    planner_agent = agents["planner"]

    latest_message = user_message.strip()
    if conversation_context and conversation_context.strip():
        task = (
            "You are receiving a healthcare chat handoff.\n\n"
            "Rules for understanding this handoff:\n"
            "- The latest user message is the most important part.\n"
            "- Recent conversation is only supporting context.\n"
            "- If the latest message changes doctor, specialty, medicine, symptom focus, or task, follow the latest message.\n"
            "- Preserve the user's exact meaning when deciding what to do next.\n\n"
            "Recent conversation:\n"
            f"{conversation_context.strip()}\n\n"
            "Latest user message:\n"
            f"{latest_message}"
        )
    else:
        task = (
            "You are receiving a healthcare chat handoff.\n\n"
            "Latest user message:\n"
            f"{latest_message}"
        )

    result = await planner_agent.run(task=task)
    last_message = result.messages[-1].content
    return str(last_message)

