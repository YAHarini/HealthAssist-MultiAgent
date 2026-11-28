import HealthTipCard from "./HealthTipCard";

const navItems = [
  { key: "chat", label: "Current Chat", icon: "chat" },
  { key: "medical-profile", label: "My Medical Profile", icon: "medical_information" },
  { key: "emergency", label: "Emergency", icon: "emergency" },
];

export default function LeftSidebar({ onNewChat, onOpenSettings, activeView, onSelectView }) {
  return (
    <aside className="flex w-64 shrink-0 flex-col justify-between border-r border-slate-200 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-900/60">
      <div className="custom-scrollbar flex-1 overflow-y-auto p-4">
        <button
          onClick={onNewChat}
          className="mb-6 flex w-full items-center justify-center gap-3 rounded-xl bg-[var(--primary)] px-4 py-3 text-white shadow-lg shadow-sky-500/20 transition hover:brightness-95"
        >
          <span className="material-symbols-outlined">add_comment</span>
          <span className="font-medium">New Chat</span>
        </button>

        <nav className="space-y-2">
          {navItems.map((item) => {
            const isActive = activeView === item.key;

            return (
              <button
                key={item.key}
                onClick={() => onSelectView(item.key)}
                className={`group flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-left text-sm font-semibold transition ${
                  isActive
                    ? "bg-white text-[var(--primary)] shadow-sm"
                    : "text-slate-600 hover:bg-white hover:text-slate-900"
                }`}
              >
                <span
                  className={`material-symbols-outlined ${
                    isActive ? "text-[var(--primary)]" : "text-slate-400 group-hover:text-[var(--primary)]"
                  }`}
                >
                  {item.icon}
                </span>
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="mt-6">
          <HealthTipCard />
        </div>
      </div>

      <div className="border-t border-slate-200 p-4 dark:border-slate-800">
        <button
          onClick={onOpenSettings}
          className="group flex w-full items-center gap-3 rounded-lg px-4 py-3 text-left text-sm font-medium text-slate-700 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          <span className="material-symbols-outlined text-slate-400 group-hover:text-[var(--primary)]">
            settings
          </span>
          Settings
        </button>
      </div>
    </aside>
  );
}
