export default function ActivityTracker() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-800">
      <div className="mb-3 flex items-center justify-between">
        <h4 className="text-xs font-bold text-slate-900 dark:text-white">Activity</h4>
        <span className="text-[10px] font-bold text-[var(--primary)]">Today</span>
      </div>

      <div className="space-y-3">
        <div>
          <div className="mb-1 flex justify-between text-[10px]">
            <span className="text-slate-500">Steps</span>
            <span className="font-bold">6,432 / 10k</span>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
            <div className="h-full w-[64%] rounded-full bg-[var(--primary)]" />
          </div>
        </div>

        <div>
          <div className="mb-1 flex justify-between text-[10px]">
            <span className="text-slate-500">Sleep Quality</span>
            <span className="font-bold">Good (7.5h)</span>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700">
            <div className="h-full w-[85%] rounded-full bg-teal-400" />
          </div>
        </div>
      </div>
    </div>
  );
}