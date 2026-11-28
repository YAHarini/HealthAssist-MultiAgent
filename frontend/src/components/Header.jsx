import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

export default function Header({ activeView = "chat", onSearchRequest, onOpenAppointment }) {
  const navigate = useNavigate();
  const [hasUpcomingAppointment, setHasUpcomingAppointment] = useState(false);
  const [patient, setPatient] = useState(() => JSON.parse(localStorage.getItem("patient") || "{}"));
  const [searchText, setSearchText] = useState("");
  const fullName = patient?.full_name || "Patient";
  const patientId = patient?.patient_id || "N/A";
  const initials = fullName
    .split(" ")
    .map((name) => name[0])
    .join("")
    .toUpperCase();

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("patient");
    navigate("/login");
  };

  const handleSearchSubmit = () => {
    const query = searchText.trim();
    if (!query) return;
    onSearchRequest?.(query, activeView);
  };

  useEffect(() => {
    let ignore = false;

    const loadAppointments = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) {
          if (!ignore) {
            setHasUpcomingAppointment(false);
          }
          return;
        }

        const response = await fetch("http://127.0.0.1:8000/appointments", {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.status === 401) {
          if (!ignore) {
            setHasUpcomingAppointment(false);
          }
          return;
        }

        const data = await response.json();
        const appointments = Array.isArray(data?.appointments) ? data.appointments : [];

        if (!ignore) {
          setHasUpcomingAppointment(appointments.length > 0);
        }
      } catch {
        if (!ignore) {
          setHasUpcomingAppointment(false);
        }
      }
    };

    loadAppointments();
    window.addEventListener("focus", loadAppointments);
    window.addEventListener("appointment-updated", handleAppointmentUpdated);
    window.addEventListener("patient-profile-updated", handleProfileUpdated);

    function handleAppointmentUpdated(event) {
      if (!ignore) {
        setHasUpcomingAppointment(Boolean(event.detail?.hasUpcomingAppointment));
      }
    }

    function handleProfileUpdated() {
      if (!ignore) {
        setPatient(JSON.parse(localStorage.getItem("patient") || "{}"));
      }
    }

    return () => {
      ignore = true;
      window.removeEventListener("focus", loadAppointments);
      window.removeEventListener("appointment-updated", handleAppointmentUpdated);
      window.removeEventListener("patient-profile-updated", handleProfileUpdated);
    };
  }, []);

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-6 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2 text-[var(--primary)]">
          <span className="material-symbols-outlined text-3xl">medical_services</span>
          <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            HealthAssist AI
          </h1>
        </div>

        <div className="relative hidden md:block">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400">
            search
          </span>
          <input
            type="text"
            value={searchText}
            onChange={(event) => setSearchText(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                handleSearchSubmit();
              }
            }}
            placeholder={
              activeView === "medical-profile"
                ? "Search profile sections, allergies..."
                : activeView === "emergency"
                  ? "Search first aid, emergency numbers..."
                  : "Search chat, appointments, medications..."
            }
            className="w-80 rounded-xl border border-transparent bg-slate-100 py-2 pl-10 pr-4 text-sm outline-none transition focus:border-[var(--primary)] focus:bg-white dark:bg-slate-800 dark:focus:bg-slate-900"
          />
        </div>
      </div>

      <div className="flex items-center gap-4">
        <button
          type="button"
          disabled={!hasUpcomingAppointment}
          onClick={() => onOpenAppointment?.({ switchToChat: true })}
          onMouseEnter={() => onOpenAppointment?.({ switchToChat: false })}
          title={
            hasUpcomingAppointment
              ? "You have an upcoming booked appointment"
              : "No upcoming booked appointment"
          }
          className={`relative rounded-full p-2 transition ${
            hasUpcomingAppointment
              ? "text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
              : "cursor-not-allowed text-slate-300 dark:text-slate-600"
          }`}
        >
          <span className="material-symbols-outlined">notifications</span>
          {hasUpcomingAppointment ? (
            <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-red-500 ring-2 ring-white dark:ring-slate-900" />
          ) : null}
        </button>

        <div className="h-8 w-px bg-slate-200 dark:bg-slate-700" />

        <div className="flex items-center gap-3">
          <div className="hidden text-right sm:block">
            <p className="text-sm font-semibold leading-none">{fullName}</p>
            <p className="mt-1 text-xs text-slate-500">Patient ID: #{patientId}</p>
          </div>

          <div className="flex h-10 w-10 items-center justify-center rounded-full border-2 border-[var(--primary)]/20 bg-[var(--primary)]/10 font-semibold text-[var(--primary)]">
            {initials}
          </div>
        </div>

        <button
          onClick={handleLogout}
          className="rounded-lg bg-red-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-600"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
