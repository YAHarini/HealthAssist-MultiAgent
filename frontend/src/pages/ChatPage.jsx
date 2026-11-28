import { useState } from "react";
import Header from "../components/Header";
import LeftSidebar from "../components/LeftSidebar";
import ChatMessages from "../components/ChatMessages";
import RightSidebar from "../components/RightSidebar";
import SettingsModal from "../components/SettingsModal";
import MedicalProfilePanel from "../components/MedicalProfilePanel";
import EmergencyPanel from "../components/EmergencyPanel";

const initialMedicalProfile = {
  healthInfo: {
    age: "",
    gender: "",
    bloodGroup: "",
    height: "",
    weight: "",
  },
  conditions: [],
  medications: [],
  drugAllergies: [],
  foodAllergies: [],
};

export default function ChatPage() {
  const [chatResetKey, setChatResetKey] = useState(0);
  const [pendingPromptRequest, setPendingPromptRequest] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [activeView, setActiveView] = useState("chat");
  const [medicalProfile, setMedicalProfile] = useState(initialMedicalProfile);
  const [searchRequest, setSearchRequest] = useState(null);

  const resetChatSession = async () => {
    try {
      const token = localStorage.getItem("token");

      if (token) {
        const response = await fetch("http://127.0.0.1:8000/chat/reset", {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.status === 401) {
          localStorage.removeItem("token");
          localStorage.removeItem("patient");
          window.location.href = "/login";
          return;
        }
      }
    } catch {
      // Keep the UI reset even if backend reset fails.
    }

    setPendingPromptRequest(null);
    setChatResetKey((current) => current + 1);
  };

  const handleQuickAction = (prompt) => {
    setPendingPromptRequest({
      id: Date.now(),
      text: prompt,
    });
  };

  const handlePromptHandled = () => {
    setPendingPromptRequest(null);
  };

  const handleNewChat = async () => {
    setActiveView("chat");
    await resetChatSession();
  };

  const triggerAppointmentFocus = (switchToChat = false) => {
    if (switchToChat) {
      setActiveView("chat");
      window.setTimeout(() => {
        window.dispatchEvent(new Event("appointment-focus"));
      }, 120);
      return;
    }

    if (activeView === "chat") {
      window.dispatchEvent(new Event("appointment-focus"));
    }
  };

  const handleSearchRequest = (query, currentView) => {
    const lowered = query.trim().toLowerCase();
    if (!lowered) return;

    if (/(appointment|doctor|book|reschedule|cancel|upcoming)/.test(lowered)) {
      setActiveView("chat");
      setSearchRequest({
        id: Date.now(),
        target: "chat",
        text: lowered,
      });
      window.setTimeout(() => {
        window.dispatchEvent(new Event("appointment-focus"));
      }, 120);
      return;
    }

    if (/(profile|medical|condition|allergy|allergies|medication|medicine|blood|weight|height|health)/.test(lowered)) {
      setActiveView("medical-profile");
      setSearchRequest({
        id: Date.now(),
        target: "medical-profile",
        text: lowered,
      });
      return;
    }

    if (/(emergency|burn|bleeding|faint|ambulance|police|fire|first aid)/.test(lowered)) {
      setActiveView("emergency");
      setSearchRequest({
        id: Date.now(),
        target: "emergency",
        text: lowered,
      });
      return;
    }

    setActiveView(currentView === "chat" ? "chat" : currentView);
    setSearchRequest({
      id: Date.now(),
      target: currentView === "chat" ? "chat" : currentView,
      text: lowered,
    });
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#f6f7f8] dark:bg-[#101a22]">
      <LeftSidebar
        onNewChat={handleNewChat}
        onOpenSettings={() => setShowSettings(true)}
        activeView={activeView}
        onSelectView={setActiveView}
      />

      <div className="flex min-h-0 flex-1 flex-col">
        <Header
          activeView={activeView}
          onSearchRequest={handleSearchRequest}
          onOpenAppointment={triggerAppointmentFocus}
        />

        <div className={`flex flex-1 overflow-hidden ${activeView === "chat" ? "flex" : "hidden"}`}>
          <div className="flex flex-1 flex-col overflow-hidden">
            <ChatMessages
              chatResetKey={chatResetKey}
              pendingPromptRequest={pendingPromptRequest}
              onPromptHandled={handlePromptHandled}
              medicalProfile={medicalProfile}
              searchRequest={searchRequest}
            />
          </div>

          <RightSidebar onQuickAction={handleQuickAction} />
        </div>

        <div
          className={`min-h-0 flex-1 overflow-hidden ${activeView === "medical-profile" ? "flex" : "hidden"}`}
        >
          <MedicalProfilePanel
            medicalProfile={medicalProfile}
            onMedicalProfileChange={setMedicalProfile}
            searchRequest={searchRequest}
          />
        </div>

        <div
          className={`min-h-0 flex-1 overflow-hidden ${activeView === "emergency" ? "flex" : "hidden"}`}
        >
          <EmergencyPanel searchRequest={searchRequest} />
        </div>
      </div>

      <SettingsModal
        isOpen={showSettings}
        onClose={() => setShowSettings(false)}
      />
    </div>
  );
}
