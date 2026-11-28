import QuickActions from "./QuickActions";
import AppointmentWidget from "./AppointmentWidget";

export default function RightSidebar({ onQuickAction }) {
  return (
    <aside className="custom-scrollbar flex w-80 shrink-0 flex-col overflow-y-auto border-l border-slate-200 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-900/60">
      <div className="space-y-8 p-6">
        <QuickActions onActionSelect={onQuickAction} />
        <AppointmentWidget />
      </div>
    </aside>
  );
}
