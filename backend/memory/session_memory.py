# backend/memory/session_memory.py

from typing import Any, Dict, List, Optional

conversation_memory: Dict[str, Any] = {}


def _new_session() -> Dict[str, Any]:
    return {
        "history": [],
        "last_doctor": None,
        "last_specialty": None,
        "last_date": None
    }

def get_session(session_id: str) -> Dict[str, Any]:
    """Get or create a session for a user"""
    if session_id not in conversation_memory:
        conversation_memory[session_id] = _new_session()

    return conversation_memory[session_id]


def store_message(session_id: str, message: str) -> None:
    """Store a message in session history"""
    session = get_session(session_id)
    session["history"].append(message)


def get_history(session_id: str) -> List[str]:
    """Get message history for a session"""
    session = get_session(session_id)
    return session["history"]


def store_context(session_id: str, key: str, value: Any) -> None:
    """Store contextual information in session"""
    session = get_session(session_id)
    session[key] = value


def get_context(session_id: str, key: str) -> Optional[Any]:
    """Retrieve contextual information from session"""
    session = get_session(session_id)
    return session.get(key)


def clear_session(session_id: str) -> None:
    """Reset a session to a fresh conversation state."""
    conversation_memory[session_id] = _new_session()
