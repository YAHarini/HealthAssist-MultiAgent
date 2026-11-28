import { useEffect, useRef, useState } from "react";
import MessageBubble from "./MessageBubble";
import MessageInput from "./MessageInput";
import ChatHeader from "./ChatHeader";

function buildGreetingMessage() {
  try {
    const patient = JSON.parse(localStorage.getItem("patient") || "{}");
    const fullName = (patient?.full_name || "").trim();
    const firstName = fullName ? fullName.split(/\s+/)[0] : "there";

    return {
      role: "assistant",
      text: `Hello ${firstName}! I'm your AI health assistant. How can I help you today?`,
    };
  } catch {
    return {
      role: "assistant",
      text: "Hello there! I'm your AI health assistant. How can I help you today?",
    };
  }
}

export default function ChatMessages({
  chatResetKey,
  pendingPromptRequest,
  onPromptHandled,
  medicalProfile,
  searchRequest,
}) {
  const [messages, setMessages] = useState(() => [buildGreetingMessage()]);
  const [searchQuery, setSearchQuery] = useState("");
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);

  const addMessage = (message) => {
    setMessages((prev) => [...prev, message]);
  };

  useEffect(() => {
    setMessages([buildGreetingMessage()]);
  }, [chatResetKey]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    if (!searchRequest?.id || searchRequest?.target !== "chat") return;

    const query = (searchRequest.text || "").trim().toLowerCase();
    setSearchQuery(query);

    if (!query) return;

    requestAnimationFrame(() => {
      const firstMatch = messagesContainerRef.current?.querySelector('[data-search-match="true"]');
      firstMatch?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }, [searchRequest, messages]);

  return (
    <div className="flex h-full flex-col">
      <ChatHeader />

      <div className="custom-scrollbar flex-1 overflow-y-auto bg-white p-6 dark:bg-slate-900">
        <div ref={messagesContainerRef} className="space-y-6">
          {messages.map((message, index) => (
            <MessageBubble
              key={index}
              role={message.role}
              searchQuery={searchQuery}
              isSearchMatch={Boolean(searchQuery) && String(message.text).toLowerCase().includes(searchQuery)}
            >
              {message.text}
            </MessageBubble>
          ))}

          <div ref={messagesEndRef} />
        </div>
      </div>

      <MessageInput
        onSend={addMessage}
        autoSendRequest={pendingPromptRequest}
        onAutoSendComplete={onPromptHandled}
        medicalProfile={medicalProfile}
      />
    </div>
  );
}
