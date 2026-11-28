import { useEffect, useRef, useState } from "react";

function formatDate(dateValue) {
  if (!dateValue) return "No date";

  const parsed = new Date(`${dateValue}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return dateValue;

  return parsed.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function getInitials(name) {
  if (!name) return "NA";

  const parts = name.replace(/^Dr\.?\s*/i, "").trim().split(/\s+/).filter(Boolean);
  return parts.slice(0, 2).map((part) => part[0]?.toUpperCase() || "").join("") || "NA";
}

function isPastDate(dateValue) {
  if (!dateValue) return false;

  const selected = new Date(`${dateValue}T00:00:00`);
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  if (Number.isNaN(selected.getTime())) return false;
  return selected < today;
}

function getTodayDateString() {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export default function AppointmentWidget() {
  const [appointment, setAppointment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [showRescheduleModal, setShowRescheduleModal] = useState(false);
  const [showCancelModal, setShowCancelModal] = useState(false);
  const [newDate, setNewDate] = useState("");
  const [newTime, setNewTime] = useState("");
  const [doctorSlots, setDoctorSlots] = useState([]);
  const [availableSlots, setAvailableSlots] = useState([]);
  const [availabilityLoading, setAvailabilityLoading] = useState(false);
  const [isAvailableDay, setIsAvailableDay] = useState(true);
  const [isHighlighted, setIsHighlighted] = useState(false);
  const cardRef = useRef(null);
  const isPastSelectedDate = isPastDate(newDate);
  const selectableDoctorSlots = isPastSelectedDate ? [] : doctorSlots;

  const handleUnauthorized = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("patient");
    window.location.href = "/login";
  };

  const loadNextAppointment = async () => {
    try {
      const token = localStorage.getItem("token");
      if (!token) {
        setAppointment(null);
        setLoading(false);
        return;
      }

      const response = await fetch("http://127.0.0.1:8000/appointments", {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.status === 401) {
        handleUnauthorized();
        return;
      }

      const data = await response.json();
      const appointments = Array.isArray(data?.appointments) ? data.appointments : [];
      const nextAppointment = appointments[0] || null;

      setAppointment(nextAppointment);
      window.dispatchEvent(
        new CustomEvent("appointment-updated", {
          detail: {
            hasUpcomingAppointment: Boolean(nextAppointment),
          },
        })
      );
      setLoading(false);
    } catch {
      setAppointment(null);
      window.dispatchEvent(
        new CustomEvent("appointment-updated", {
          detail: {
            hasUpcomingAppointment: false,
          },
        })
      );
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNextAppointment();
  }, []);

  useEffect(() => {
    const handleAppointmentFocus = () => {
      cardRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      setIsHighlighted(true);
      window.setTimeout(() => setIsHighlighted(false), 1800);
    };

    window.addEventListener("appointment-focus", handleAppointmentFocus);
    return () => {
      window.removeEventListener("appointment-focus", handleAppointmentFocus);
    };
  }, []);

  useEffect(() => {
    if (!showRescheduleModal || !appointment?.doctor_id || !newDate) return;

    let ignore = false;

    if (isPastDate(newDate)) {
      setAvailabilityLoading(false);
      setDoctorSlots([]);
      setAvailableSlots([]);
      setIsAvailableDay(false);
      setNewTime("");
      return undefined;
    }

    async function loadAvailability() {
      try {
        setAvailabilityLoading(true);

        const token = localStorage.getItem("token");
        const response = await fetch(
          `http://127.0.0.1:8000/doctors/${appointment.doctor_id}/availability?appointment_date=${encodeURIComponent(newDate)}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        if (response.status === 401) {
          handleUnauthorized();
          return;
        }

        const data = await response.json();
        const allSlots = Array.isArray(data?.all_slots) ? data.all_slots : [];
        const slots = Array.isArray(data?.slots) ? data.slots : [];

        if (!ignore) {
          setDoctorSlots(allSlots);
          setAvailableSlots(slots);
          setIsAvailableDay(Boolean(data?.is_available_day));
          if (!slots.includes(newTime)) {
            setNewTime("");
          }
        }
      } catch {
        if (!ignore) {
          setDoctorSlots([]);
          setAvailableSlots([]);
          setIsAvailableDay(false);
          setNewTime("");
        }
      } finally {
        if (!ignore) {
          setAvailabilityLoading(false);
        }
      }
    }

    loadAvailability();

    return () => {
      ignore = true;
    };
  }, [showRescheduleModal, appointment, newDate]);

  const handleCancel = async () => {
    if (!appointment?.appointment_id) return;

    try {
      setActionLoading(true);
      setStatusMessage("");

      const token = localStorage.getItem("token");
      const response = await fetch("http://127.0.0.1:8000/appointments/cancel", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ appointment_id: appointment.appointment_id }),
      });

      if (response.status === 401) {
        handleUnauthorized();
        return;
      }

      const data = await response.json();
      setStatusMessage(data?.message || "Appointment cancelled successfully.");
      setShowCancelModal(false);
      await loadNextAppointment();
    } catch {
      setStatusMessage("Unable to cancel the appointment right now.");
    } finally {
      setActionLoading(false);
    }
  };

  const openRescheduleModal = () => {
    if (!appointment) return;

    setNewDate(appointment.appointment_date || "");
    setNewTime("");
    setDoctorSlots([]);
    setAvailableSlots([]);
    setIsAvailableDay(true);
    setShowRescheduleModal(true);
  };

  const closeRescheduleModal = () => {
    if (actionLoading) return;
    setShowRescheduleModal(false);
  };

  const openCancelModal = () => {
    if (!appointment) return;
    setShowCancelModal(true);
  };

  const closeCancelModal = () => {
    if (actionLoading) return;
    setShowCancelModal(false);
  };

  const submitReschedule = async () => {
    if (!appointment?.appointment_id || !newDate || !newTime) return;

    try {
      setActionLoading(true);
      setStatusMessage("");

      const token = localStorage.getItem("token");
      const response = await fetch("http://127.0.0.1:8000/appointments/reschedule", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          appointment_id: appointment.appointment_id,
          new_date: newDate,
          new_time: newTime,
        }),
      });

      if (response.status === 401) {
        handleUnauthorized();
        return;
      }

      const data = await response.json();
      setStatusMessage(data?.message || "Appointment updated.");
      setShowRescheduleModal(false);
      await loadNextAppointment();
    } catch {
      setStatusMessage("Unable to reschedule the appointment right now.");
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <>
      <div ref={cardRef}>
        <h4 className="mb-4 text-xs font-bold uppercase tracking-widest text-slate-400">
          Upcoming Next
        </h4>

        <div
          className={`rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition dark:border-slate-700 dark:bg-slate-800 ${
            isHighlighted ? "ring-2 ring-[var(--primary)]/40 shadow-lg shadow-sky-500/10" : ""
          }`}
        >
          {loading ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">Loading next appointment...</p>
          ) : !appointment ? (
            <p className="text-sm text-slate-500 dark:text-slate-400">No upcoming appointment for this patient.</p>
          ) : (
            <>
              <div className="mb-4 flex gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-sky-100 font-semibold text-sky-600 dark:bg-slate-700">
                  {getInitials(appointment.doctor_name)}
                </div>

                <div>
                  <p className="text-sm font-bold leading-none">{appointment.doctor_name || "Doctor"}</p>
                  <p className="mt-1 text-[10px] font-medium text-[var(--primary)]">
                    {appointment.specialty || "Specialist"}
                  </p>
                </div>
              </div>

              <div className="mb-4 flex items-center gap-4 rounded-lg bg-slate-50 p-2 text-xs text-slate-600 dark:bg-slate-900/50 dark:text-slate-400">
                <div className="flex items-center gap-1">
                  <span className="material-symbols-outlined text-sm">calendar_month</span>
                  <span>{formatDate(appointment.appointment_date)}</span>
                </div>

                <div className="flex items-center gap-1">
                  <span className="material-symbols-outlined text-sm">schedule</span>
                  <span>{appointment.appointment_time || "N/A"}</span>
                </div>
              </div>

              {statusMessage ? (
                <p className="mb-4 text-xs font-medium text-slate-500 dark:text-slate-400">{statusMessage}</p>
              ) : null}

              <div className="flex gap-2">
                <button
                  onClick={openRescheduleModal}
                  disabled={actionLoading}
                  className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-[11px] font-bold text-slate-700 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-700"
                >
                  {actionLoading ? "Working..." : "Reschedule"}
                </button>
                <button
                  onClick={openCancelModal}
                  disabled={actionLoading}
                  className="flex-1 rounded-lg border border-red-100 px-3 py-2 text-[11px] font-bold text-red-500 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60 dark:border-red-900/30 dark:hover:bg-red-900/10"
                >
                  {actionLoading ? "Working..." : "Cancel"}
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      {showRescheduleModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-5 shadow-2xl dark:bg-slate-800">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Reschedule Appointment</h3>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Choose a new date and time for your appointment.
            </p>

            <div className="mt-4 space-y-4">
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Date
                <input
                  type="date"
                  value={newDate}
                  onChange={(event) => setNewDate(event.target.value)}
                  min={getTodayDateString()}
                  className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[var(--primary)] dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </label>

              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                Time
                <select
                  value={newTime}
                  onChange={(event) => setNewTime(event.target.value)}
                  disabled={isPastSelectedDate}
                  className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-[var(--primary)] dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                >
                  <option value="">
                    {isPastSelectedDate
                      ? "Past dates are not available"
                      : availabilityLoading
                        ? "Loading times..."
                        : "Select a time"}
                  </option>
                  {selectableDoctorSlots.map((timeOption) => (
                    <option
                      key={timeOption}
                      value={timeOption}
                      disabled={!availableSlots.includes(timeOption)}
                    >
                      {timeOption}
                    </option>
                  ))}
                </select>
              </label>

              {newDate && isPastSelectedDate ? (
                <p className="text-xs text-red-500">
                  Past dates are not allowed. Please choose today or a future date.
                </p>
              ) : null}

              {!availabilityLoading && newDate && doctorSlots.length === 0 ? (
                <p className="text-xs text-red-500">
                  This doctor does not have any configured consultation slots for the selected date.
                </p>
              ) : null}

              {!availabilityLoading && doctorSlots.length > 0 && !isAvailableDay ? (
                <p className="text-xs text-amber-600">
                  This doctor is not available on the selected day. All configured slots are disabled.
                </p>
              ) : null}

              {!availabilityLoading && isAvailableDay && doctorSlots.length > 0 && availableSlots.length === 0 ? (
                <p className="text-xs text-amber-600">
                  All slots for this doctor are already booked on the selected date.
                </p>
              ) : null}
            </div>

            <div className="mt-5 flex gap-3">
              <button
                onClick={closeRescheduleModal}
                disabled={actionLoading}
                className="flex-1 rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-700"
              >
                Close
              </button>
              <button
                onClick={submitReschedule}
                disabled={actionLoading || !newDate || !newTime}
                className="flex-1 rounded-xl bg-[var(--primary)] px-4 py-2 text-sm font-medium text-white transition hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {actionLoading ? "Saving..." : "Confirm"}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {showCancelModal ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-5 shadow-2xl dark:bg-slate-800">
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Cancel Appointment</h3>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Are you sure you want to cancel this appointment?
            </p>

            <div className="mt-5 flex gap-3">
              <button
                onClick={closeCancelModal}
                disabled={actionLoading}
                className="flex-1 rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-700"
              >
                Keep
              </button>
              <button
                onClick={handleCancel}
                disabled={actionLoading}
                className="flex-1 rounded-xl bg-red-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-600 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {actionLoading ? "Cancelling..." : "Cancel Appointment"}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
