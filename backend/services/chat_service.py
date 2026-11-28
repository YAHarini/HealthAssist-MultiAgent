from agents.autogen_team import run_autogen_chat
from memory.session_memory import get_session, store_message, get_history, store_context
from utils.response_formatter import format_response_to_natural_language
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)


def _build_medical_profile_context(medical_profile: Optional[dict[str, Any]]) -> str:
    if not medical_profile or not isinstance(medical_profile, dict):
        return ""

    lines: list[str] = []

    health_info = medical_profile.get("health_info") or {}
    if isinstance(health_info, dict):
        details = []
        for label, key in [
            ("Age", "age"),
            ("Gender", "gender"),
            ("Blood group", "bloodGroup"),
            ("Height (cm)", "height"),
            ("Weight (kg)", "weight"),
        ]:
            value = str(health_info.get(key, "")).strip()
            if value:
                details.append(f"{label}: {value}")
        if details:
            lines.append("Basic health info: " + "; ".join(details))

    conditions = medical_profile.get("conditions") or []
    if isinstance(conditions, list) and conditions:
        condition_parts = []
        for item in conditions:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            note = str(item.get("note", "")).strip()
            if name and note:
                condition_parts.append(f"{name} ({note})")
            elif name:
                condition_parts.append(name)
        if condition_parts:
            lines.append("Existing medical conditions: " + ", ".join(condition_parts))

    medications = medical_profile.get("medications") or []
    if isinstance(medications, list) and medications:
        medication_parts = []
        for item in medications:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            dosage = str(item.get("dosage", "")).strip()
            frequency = str(item.get("frequency", "")).strip()
            med_type = str(item.get("type", "")).strip()
            if not name:
                continue
            detail_bits = [bit for bit in [dosage, frequency, med_type] if bit]
            if detail_bits:
                medication_parts.append(f"{name} ({', '.join(detail_bits)})")
            else:
                medication_parts.append(name)
        if medication_parts:
            lines.append("Current medications and injections: " + ", ".join(medication_parts))

    allergies = medical_profile.get("allergies") or {}
    if isinstance(allergies, dict):
        drug_allergies = [str(item).strip() for item in (allergies.get("drug") or []) if str(item).strip()]
        food_allergies = [str(item).strip() for item in (allergies.get("food") or []) if str(item).strip()]
        if drug_allergies:
            lines.append("Drug allergies: " + ", ".join(drug_allergies))
        if food_allergies:
            lines.append("Food allergies: " + ", ".join(food_allergies))

    if not lines:
        return ""

    return (
        "Optional medical profile supplied by the user for chat context only. "
        "Use it carefully as supportive background and do not claim it is permanently stored.\n"
        + "\n".join(lines)
    )


def _build_conversation_context(session_id: str, medical_profile: Optional[dict[str, Any]]) -> str:
    context_parts: list[str] = []

    medical_profile_context = _build_medical_profile_context(medical_profile)
    if medical_profile_context:
        context_parts.append(medical_profile_context)

    history = get_history(session_id)
    recent_history = "\n".join(history[-7:-1]) if len(history) > 1 else ""
    if recent_history:
        context_parts.append("Recent conversation:\n" + recent_history)

    return "\n\n".join(context_parts)


async def handle_chat(message: str, patient_id: int, medical_profile: Optional[dict[str, Any]] = None) -> str:
    """Handle incoming chat message for authenticated patient using planner-led coordination."""
    try:
        session_id = f"patient_{patient_id}"

        store_context("default_user", "patient_id", patient_id)
        get_session(session_id)
        store_context(session_id, "transient_medical_profile_data", medical_profile or {})
        store_message(session_id, message)

        context = _build_conversation_context(session_id, medical_profile)
        store_context(session_id, "transient_medical_profile_context", context)
        response = await run_autogen_chat(message, patient_id, context)

        formatted_response = format_response_to_natural_language(str(response))
        store_message(session_id, formatted_response)
        return formatted_response

    except Exception as e:
        logger.exception("Error handling chat message: %s", e)
        return "I encountered an error processing your message. Please try again."
