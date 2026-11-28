export default function ChatHeader() {
  return (
    <div className="flex items-center border-b border-slate-200 bg-white px-6 py-4 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center gap-4">
        <div className="relative">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--primary)] text-white shadow-md">
            <span className="material-symbols-outlined text-2xl">smart_toy</span>
          </div>
          <span className="absolute -bottom-0.5 -right-0.5 h-3.5 w-3.5 rounded-full border-2 border-white bg-green-500 dark:border-slate-900" />
        </div>

        <div>
          <h2 className="font-bold leading-tight text-slate-900 dark:text-white">
            HealthAssist AI
          </h2>
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium uppercase tracking-wider text-green-500">
              Online
            </span>
            <span className="text-xs text-slate-400">
              • Your multi-agent medical assistant
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
