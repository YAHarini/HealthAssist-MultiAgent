export default function HealthTipCard() {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[var(--primary)] to-blue-600 p-5 text-white shadow-lg">
      <div className="absolute -right-4 -top-4 opacity-10">
        <span className="material-symbols-outlined text-8xl">lightbulb</span>
      </div>

      <div className="relative z-10">
        <div className="mb-3 flex items-center gap-2">
          <span className="material-symbols-outlined text-sm">lightbulb</span>
          <h4 className="text-xs font-bold uppercase">Daily Health Tip</h4>
        </div>

        <p className="text-sm font-medium leading-relaxed">
          &quot;Stay hydrated and rest if experiencing mild fever. Aim for at least
          7–8 hours of sleep tonight.&quot;
        </p>
      </div>
    </div>
  );
}