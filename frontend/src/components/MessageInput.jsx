import axios from "axios";
import { useEffect, useRef, useState } from "react";

function buildMedicalProfilePayload(profile) {
  if (!profile) return null;

  const payload = {
    health_info: profile.healthInfo || {},
    conditions: profile.conditions || [],
    medications: profile.medications || [],
    allergies: {
      drug: profile.drugAllergies || [],
      food: profile.foodAllergies || [],
    },
  };

  const hasHealthInfo = Object.values(payload.health_info).some((value) => String(value || "").trim() !== "");
  const hasConditions = payload.conditions.length > 0;
  const hasMedications = payload.medications.length > 0;
  const hasDrugAllergies = payload.allergies.drug.length > 0;
  const hasFoodAllergies = payload.allergies.food.length > 0;

  return hasHealthInfo || hasConditions || hasMedications || hasDrugAllergies || hasFoodAllergies
    ? payload
    : null;
}

export default function MessageInput({ onSend, autoSendRequest, onAutoSendComplete, medicalProfile }) {
  const [text, setText] = useState("");
  const lastHandledAutoSendId = useRef(null);

  const handleUnauthorized = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("patient");
    onSend({
      role: "assistant",
      text: "Your session has expired. Please log in again.",
    });
    window.location.href = "/login";
  };

  const sendMessage = async (rawText) => {
    const messageText = rawText.trim();
    if (!messageText) return;

    onSend({
      role: "user",
      text: messageText,
    });

    try {
      const token = localStorage.getItem("token");
      const medicalProfilePayload = buildMedicalProfilePayload(medicalProfile);

      const response = await axios.post(
        "http://127.0.0.1:8000/chat",
        {
          message: messageText,
          medical_profile: medicalProfilePayload,
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
        }
      );

      onSend({
        role: "assistant",
        text: response.data.response,
      });
    } catch (error) {
      if (error?.response?.status === 401) {
        handleUnauthorized();
        return;
      }

      onSend({
        role: "assistant",
        text: "Error connecting to backend. Please try again.",
      });
    }
  };

  const handleSend = async () => {
    await sendMessage(text);
    setText("");
  };

  useEffect(() => {
    if (!autoSendRequest?.id || !autoSendRequest?.text) return;
    if (lastHandledAutoSendId.current === autoSendRequest.id) return;

    lastHandledAutoSendId.current = autoSendRequest.id;

    let cancelled = false;

    async function runAutoSend() {
      await sendMessage(autoSendRequest.text);
      if (!cancelled) {
        onAutoSendComplete?.();
      }
    }

    runAutoSend();

    return () => {
      cancelled = true;
    };
  }, [autoSendRequest, onAutoSendComplete, medicalProfile]);

  const handleKeyPress = (event) => {
    if (event.key === "Enter") {
      handleSend();
    }
  };

  return (
    <div className="flex items-center gap-3 border-t border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <input
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={handleKeyPress}
        placeholder="Describe your symptoms..."
        className="flex-1 rounded-xl border border-slate-200 px-4 py-2 text-sm outline-none focus:border-[#2b9dee] dark:border-slate-700 dark:bg-slate-800 dark:text-white"
      />

      <button
        onClick={handleSend}
        className="rounded-xl bg-[#2b9dee] px-5 py-2 text-sm font-medium text-white transition hover:brightness-95"
      >
        Send
      </button>
    </div>
  );
}
