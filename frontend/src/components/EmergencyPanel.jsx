import { useEffect, useRef, useState } from "react";

const emergencyNumbers = [
  { label: "Ambulance / Medical", number: "108", accent: "border-red-500" },
  { label: "Police", number: "100", accent: "border-blue-500" },
  { label: "Fire", number: "101", accent: "border-orange-500" },
];

const firstAidTips = [
  {
    title: "For burns",
    tips: [
      "Cool under running water for 10 minutes.",
      "Remove rings or tight items near the burn area.",
      "Cover loosely with a clean cloth or sterile dressing.",
    ],
  },
  {
    title: "For bleeding",
    tips: [
      "Apply firm pressure with a clean cloth.",
      "Keep the injured area elevated if possible.",
      "Do not remove soaked cloth; add another layer instead.",
    ],
  },
  {
    title: "For fainting",
    tips: [
      "Lay the person down and elevate the legs.",
      "Loosen tight clothing and ensure fresh air.",
      "If they do not wake quickly, seek emergency help.",
    ],
  },
];

export default function EmergencyPanel({ searchRequest }) {
  const [highlightedSection, setHighlightedSection] = useState("");
  const numbersRef = useRef(null);
  const notesRef = useRef(null);
  const firstAidRef = useRef(null);

  useEffect(() => {
    if (!searchRequest?.id || searchRequest?.target !== "emergency") return;

    const query = (searchRequest.text || "").toLowerCase();
    let targetKey = "numbers";

    if (/(burn|bleeding|faint|first aid|syncope)/.test(query)) {
      targetKey = "firstAid";
    } else if (/(location|note|notes)/.test(query)) {
      targetKey = "notes";
    }

    const targetMap = {
      numbers: numbersRef,
      notes: notesRef,
      firstAid: firstAidRef,
    };

    setHighlightedSection(targetKey);
    targetMap[targetKey]?.current?.scrollIntoView({ behavior: "smooth", block: "start" });

    const timer = window.setTimeout(() => setHighlightedSection(""), 1800);
    return () => window.clearTimeout(timer);
  }, [searchRequest]);

  return (
    <div className="custom-scrollbar h-full flex-1 overflow-y-auto bg-[#f6f7f8] p-6">
      <div className="mx-auto max-w-6xl space-y-6">
        <section className="rounded-[30px] bg-gradient-to-r from-[#e51c1c] to-[#c91010] p-8 text-white shadow-lg shadow-red-500/20">
          <div className="flex flex-col gap-6">
            <div className="max-w-3xl">
              <p className="inline-flex items-center gap-2 rounded-full bg-white/15 px-4 py-2 text-xs font-bold uppercase tracking-[0.25em]">
                <span className="material-symbols-outlined text-sm">emergency</span>
                Active Emergency Mode
              </p>
              <h2 className="mt-5 text-4xl font-black tracking-tight">Immediate Assistance Required?</h2>
              <p className="mt-4 text-lg text-red-50">
                Your safety comes first. Use the numbers below to contact emergency services
                immediately, then follow the quick first-aid guidance while help is on the way.
              </p>
            </div>
          </div>
        </section>

        <div className="grid gap-6 xl:grid-cols-[1.6fr,0.85fr]">
          <section
            ref={numbersRef}
            className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
              highlightedSection === "numbers" ? "ring-2 ring-[var(--primary)]/40" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-red-100 text-red-600">
                <span className="material-symbols-outlined">local_hospital</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-slate-900">Emergency Call Numbers</h3>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {emergencyNumbers.map((item) => (
                <div
                  key={item.label}
                  className={`rounded-[24px] border-l-4 ${item.accent} bg-slate-50 p-5`}
                >
                  <p className="text-sm font-medium text-slate-500">{item.label}</p>
                  <p className="mt-2 text-4xl font-black tracking-tight text-slate-900">{item.number}</p>
                </div>
              ))}
            </div>
          </section>

          <section
            ref={notesRef}
            className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
              highlightedSection === "notes" ? "ring-2 ring-[var(--primary)]/40" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-[var(--primary)]">
                <span className="material-symbols-outlined">location_on</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-slate-900">Emergency Notes</h3>
              </div>
            </div>

            <div className="space-y-4">
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="font-semibold text-slate-900">Share your location clearly</p>
                <p className="mt-1 text-sm text-slate-600">
                  Tell responders your nearest landmark, street name, and floor if you are indoors.
                </p>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="font-semibold text-slate-900">Keep medical details ready</p>
                <p className="mt-1 text-sm text-slate-600">
                  Mention known allergies, current medications, and any existing medical conditions.
                </p>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <p className="font-semibold text-slate-900">Stay on the line if safe</p>
                <p className="mt-1 text-sm text-slate-600">
                  Do not hang up until the dispatcher says it is okay, unless your safety requires it.
                </p>
              </div>
            </div>
          </section>
        </div>

        <section
          ref={firstAidRef}
          className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
            highlightedSection === "firstAid" ? "ring-2 ring-[var(--primary)]/40" : ""
          }`}
        >
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-100 text-orange-500">
              <span className="material-symbols-outlined">health_and_safety</span>
            </div>
            <div>
              <h3 className="text-2xl font-bold text-slate-900">First Aid Tips</h3>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            {firstAidTips.map((card) => (
              <div key={card.title} className="rounded-[24px] border border-slate-200 bg-slate-50 p-5">
                <h4 className="text-xl font-bold text-slate-900">{card.title}</h4>
                <ul className="mt-4 space-y-3 text-sm text-slate-600">
                  {card.tips.map((tip, index) => (
                    <li key={tip} className="flex items-start gap-3">
                      <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--primary)] text-[11px] font-bold text-white">
                        {index + 1}
                      </span>
                      <span>{tip}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
