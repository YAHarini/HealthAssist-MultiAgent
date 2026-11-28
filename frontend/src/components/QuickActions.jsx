const actions = [
  {
    icon: "medical_mask",
    label: "Symptom Check",
    danger: false,
    prompt: "I want a symptom check.",
  },
  {
    icon: "calendar_add_on",
    label: "Book Appt.",
    danger: false,
    prompt: "I want to book an appointment.",
  },
  {
    icon: "question_answer",
    label: "Meds Q&A",
    danger: false,
    prompt: "I have a question about my medicine.",
  },
  {
    icon: "emergency",
    label: "Emergency",
    danger: true,
    prompt: "I need emergency help.",
  },
];

export default function QuickActions({ onActionSelect }) {
  return (
    <div>
      <h4 className="mb-4 text-xs font-bold uppercase tracking-widest text-slate-400">
        Quick Actions
      </h4>

      <div className="grid grid-cols-2 gap-3">
        {actions.map((action) => (
          <button
            key={action.label}
            onClick={() => onActionSelect?.(action.prompt)}
            className={`group flex flex-col items-center justify-center rounded-xl border bg-white p-4 shadow-sm transition dark:bg-slate-800 ${
              action.danger
                ? "border-slate-200 hover:border-red-500 dark:border-slate-700"
                : "border-slate-200 hover:border-[var(--primary)] dark:border-slate-700"
            }`}
          >
            <span
              className={`material-symbols-outlined mb-2 ${
                action.danger ? "text-red-500" : "text-[var(--primary)]"
              }`}
            >
              {action.icon}
            </span>
            <span className="text-xs font-semibold">{action.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
