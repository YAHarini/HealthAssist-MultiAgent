import { useEffect, useMemo, useRef, useState } from "react";

const bloodGroups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];
const medicationTypes = ["Tablet", "Injection", "Syrup"];

const emptyMedicalProfile = {
  healthInfo: {
    age: "",
    gender: "",
    bloodGroup: "",
    height: "",
    weight: "",
  },
  conditions: [],
  medications: [],
  drugAllergies: [],
  foodAllergies: [],
};

export default function MedicalProfilePanel({ medicalProfile, onMedicalProfileChange, searchRequest }) {
  const [conditionName, setConditionName] = useState("");
  const [conditionNote, setConditionNote] = useState("");
  const [medicationForm, setMedicationForm] = useState({
    name: "",
    dosage: "",
    frequency: "",
    type: "",
  });
  const [drugAllergyInput, setDrugAllergyInput] = useState("");
  const [foodAllergyInput, setFoodAllergyInput] = useState("");
  const [highlightedSection, setHighlightedSection] = useState("");

  const basicInfoRef = useRef(null);
  const conditionsRef = useRef(null);
  const medicationsRef = useRef(null);
  const allergiesRef = useRef(null);

  const healthInfo = medicalProfile?.healthInfo || emptyMedicalProfile.healthInfo;
  const conditions = medicalProfile?.conditions || [];
  const medications = medicalProfile?.medications || [];
  const drugAllergies = medicalProfile?.drugAllergies || [];
  const foodAllergies = medicalProfile?.foodAllergies || [];

  const bmi = useMemo(() => {
    const heightCm = Number(healthInfo.height);
    const weightKg = Number(healthInfo.weight);
    if (!heightCm || !weightKg) return null;

    const heightM = heightCm / 100;
    const bmiValue = weightKg / (heightM * heightM);
    return bmiValue.toFixed(1);
  }, [healthInfo.height, healthInfo.weight]);

  const updateHealthInfo = (key, value) => {
    onMedicalProfileChange((current) => ({
      ...current,
      healthInfo: {
        ...current.healthInfo,
        [key]: value,
      },
    }));
  };

  const addCondition = () => {
    const trimmedName = conditionName.trim();
    if (!trimmedName) return;

    onMedicalProfileChange((current) => ({
      ...current,
      conditions: [
        ...current.conditions,
        {
          id: Date.now(),
          name: trimmedName,
          note: conditionNote.trim(),
        },
      ],
    }));
    setConditionName("");
    setConditionNote("");
  };

  const removeCondition = (id) => {
    onMedicalProfileChange((current) => ({
      ...current,
      conditions: current.conditions.filter((condition) => condition.id !== id),
    }));
  };

  const addMedication = () => {
    if (
      !medicationForm.name.trim() ||
      !medicationForm.dosage.trim() ||
      !medicationForm.frequency.trim() ||
      !medicationForm.type
    ) {
      return;
    }

    onMedicalProfileChange((current) => ({
      ...current,
      medications: [
        ...current.medications,
        {
          id: Date.now(),
          name: medicationForm.name.trim(),
          dosage: medicationForm.dosage.trim(),
          frequency: medicationForm.frequency.trim(),
          type: medicationForm.type,
        },
      ],
    }));
    setMedicationForm({
      name: "",
      dosage: "",
      frequency: "",
      type: "",
    });
  };

  const removeMedication = (id) => {
    onMedicalProfileChange((current) => ({
      ...current,
      medications: current.medications.filter((medication) => medication.id !== id),
    }));
  };

  const addAllergy = (kind) => {
    const value = kind === "drug" ? drugAllergyInput.trim() : foodAllergyInput.trim();
    if (!value) return;

    onMedicalProfileChange((current) => ({
      ...current,
      drugAllergies:
        kind === "drug" ? [...current.drugAllergies, value] : current.drugAllergies,
      foodAllergies:
        kind === "food" ? [...current.foodAllergies, value] : current.foodAllergies,
    }));

    if (kind === "drug") {
      setDrugAllergyInput("");
    } else {
      setFoodAllergyInput("");
    }
  };

  const removeAllergy = (kind, allergy) => {
    onMedicalProfileChange((current) => ({
      ...current,
      drugAllergies:
        kind === "drug"
          ? current.drugAllergies.filter((item) => item !== allergy)
          : current.drugAllergies,
      foodAllergies:
        kind === "food"
          ? current.foodAllergies.filter((item) => item !== allergy)
          : current.foodAllergies,
    }));
  };

  const handleClearProfile = () => {
    onMedicalProfileChange(emptyMedicalProfile);
    setConditionName("");
    setConditionNote("");
    setMedicationForm({
      name: "",
      dosage: "",
      frequency: "",
      type: "",
    });
    setDrugAllergyInput("");
    setFoodAllergyInput("");
  };

  useEffect(() => {
    if (!searchRequest?.id || searchRequest?.target !== "medical-profile") return;

    const query = (searchRequest.text || "").toLowerCase();
    let targetKey = "basic";

    if (/(condition|disease|asthma|diabetes|hypertension)/.test(query)) {
      targetKey = "conditions";
    } else if (/(medication|medicine|tablet|injection|syrup|dosage)/.test(query)) {
      targetKey = "medications";
    } else if (/(allergy|allergies|food|drug)/.test(query)) {
      targetKey = "allergies";
    }

    const targetMap = {
      basic: basicInfoRef,
      conditions: conditionsRef,
      medications: medicationsRef,
      allergies: allergiesRef,
    };

    setHighlightedSection(targetKey);
    targetMap[targetKey]?.current?.scrollIntoView({ behavior: "smooth", block: "start" });

    const timer = window.setTimeout(() => setHighlightedSection(""), 1800);
    return () => window.clearTimeout(timer);
  }, [searchRequest]);

  return (
    <div className="custom-scrollbar h-full flex-1 overflow-y-auto bg-[#f6f7f8] p-6">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col gap-4 rounded-[28px] bg-white p-8 shadow-sm md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.3em] text-[var(--primary)]">
              Personal Health Hub
            </p>
            <h2 className="mt-2 text-4xl font-black tracking-tight text-slate-900">
              My Medical Profile
            </h2>
            <p className="mt-3 max-w-3xl text-base text-slate-600">
              Filling this profile is optional. If you add information here, it is used only as
              local context to help the chat respond more personally. It is not stored in the
              database, and you can clear it any time.
            </p>
          </div>

          <button
            type="button"
            onClick={handleClearProfile}
            className="rounded-2xl border border-red-200 px-5 py-3 text-sm font-semibold text-red-500 transition hover:bg-red-50"
          >
            Clear Profile
          </button>
        </div>

        <div className="grid gap-6 xl:grid-cols-[1.1fr,1.4fr]">
          <section
            ref={basicInfoRef}
            className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
              highlightedSection === "basic" ? "ring-2 ring-[var(--primary)]/40" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-[var(--primary)]">
                <span className="material-symbols-outlined">ecg_heart</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-slate-900">Basic Health Info</h3>
                <p className="text-sm text-slate-500">Optional background details for better context.</p>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="text-sm font-medium text-slate-700">
                Age
                <input
                  type="number"
                  value={healthInfo.age}
                  onChange={(event) => updateHealthInfo("age", event.target.value)}
                  placeholder="Example: 34"
                  className="mt-2 w-full rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
                />
              </label>

              <label className="text-sm font-medium text-slate-700">
                Gender
                <select
                  value={healthInfo.gender}
                  onChange={(event) => updateHealthInfo("gender", event.target.value)}
                  className="mt-2 w-full rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
                >
                  <option value="">Select gender</option>
                  <option>Female</option>
                  <option>Male</option>
                  <option>Other</option>
                </select>
              </label>

              <div className="sm:col-span-2">
                <p className="text-sm font-medium text-slate-700">Blood Group</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {bloodGroups.map((group) => (
                    <button
                      key={group}
                      type="button"
                      onClick={() => updateHealthInfo("bloodGroup", group)}
                      className={`rounded-2xl px-4 py-2 text-sm font-semibold transition ${
                        healthInfo.bloodGroup === group
                          ? "bg-[var(--primary)] text-white"
                          : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                      }`}
                    >
                      {group}
                    </button>
                  ))}
                </div>
                {!healthInfo.bloodGroup ? (
                  <p className="mt-2 text-xs text-slate-500">Example: choose O+, A+, or your known group.</p>
                ) : null}
              </div>

              <label className="text-sm font-medium text-slate-700">
                Height (cm)
                <input
                  type="number"
                  value={healthInfo.height}
                  onChange={(event) => updateHealthInfo("height", event.target.value)}
                  placeholder="Example: 170"
                  className="mt-2 w-full rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
                />
              </label>

              <label className="text-sm font-medium text-slate-700">
                Weight (kg)
                <input
                  type="number"
                  value={healthInfo.weight}
                  onChange={(event) => updateHealthInfo("weight", event.target.value)}
                  placeholder="Example: 70"
                  className="mt-2 w-full rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
                />
              </label>
            </div>

            <div className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
              BMI:{" "}
              <span className="font-bold text-[var(--primary)]">
                {bmi ? `${bmi}` : "Add height and weight"}
              </span>
            </div>
          </section>

          <section
            ref={conditionsRef}
            className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
              highlightedSection === "conditions" ? "ring-2 ring-[var(--primary)]/40" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600">
                <span className="material-symbols-outlined">medical_information</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-slate-900">Existing Medical Conditions</h3>
                <p className="text-sm text-slate-500">Optional conditions and severity notes.</p>
              </div>
            </div>

            <div className="flex flex-wrap gap-3">
              {conditions.length > 0 ? (
                conditions.map((condition) => (
                  <div
                    key={condition.id}
                    className="flex items-center gap-3 rounded-full border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700"
                  >
                    <div>
                      <p className="font-semibold">{condition.name}</p>
                      {condition.note ? <p className="text-xs text-slate-500">{condition.note}</p> : null}
                    </div>
                    <button
                      type="button"
                      onClick={() => removeCondition(condition.id)}
                      className="text-slate-400 transition hover:text-slate-700"
                    >
                      <span className="material-symbols-outlined text-base">close</span>
                    </button>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-500">
                  No conditions added yet. Example: Diabetes, Asthma, Hypertension.
                </p>
              )}
            </div>

            <div className="mt-6 grid gap-3 md:grid-cols-[1fr,1fr,auto]">
              <input
                type="text"
                placeholder="Condition name, e.g. Asthma"
                value={conditionName}
                onChange={(event) => setConditionName(event.target.value)}
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              />
              <input
                type="text"
                placeholder="Note or severity, e.g. Mild"
                value={conditionNote}
                onChange={(event) => setConditionNote(event.target.value)}
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              />
              <button
                type="button"
                onClick={addCondition}
                className="rounded-2xl bg-[var(--primary)] px-5 py-3 text-sm font-semibold text-white transition hover:brightness-95"
              >
                Add
              </button>
            </div>
          </section>
        </div>

        <div className="grid gap-6 xl:grid-cols-[1.35fr,0.75fr]">
          <section
            ref={medicationsRef}
            className={`rounded-[28px] bg-white p-6 shadow-sm transition ${
              highlightedSection === "medications" ? "ring-2 ring-[var(--primary)]/40" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-[var(--primary)]">
                <span className="material-symbols-outlined">pill</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold text-slate-900">Current Medications & Injections</h3>
                <p className="text-sm text-slate-500">Optional treatments to help the chat avoid missing context.</p>
              </div>
            </div>

            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              <input
                type="text"
                placeholder="Medicine name, e.g. Metformin"
                value={medicationForm.name}
                onChange={(event) =>
                  setMedicationForm((current) => ({ ...current, name: event.target.value }))
                }
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              />
              <input
                type="text"
                placeholder="Dosage, e.g. 500mg"
                value={medicationForm.dosage}
                onChange={(event) =>
                  setMedicationForm((current) => ({ ...current, dosage: event.target.value }))
                }
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              />
              <input
                type="text"
                placeholder="Frequency, e.g. Twice daily"
                value={medicationForm.frequency}
                onChange={(event) =>
                  setMedicationForm((current) => ({ ...current, frequency: event.target.value }))
                }
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              />
              <select
                value={medicationForm.type}
                onChange={(event) =>
                  setMedicationForm((current) => ({ ...current, type: event.target.value }))
                }
                className="rounded-2xl bg-slate-100 px-4 py-3 outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
              >
                <option value="">Select type</option>
                {medicationTypes.map((option) => (
                  <option key={option}>{option}</option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={addMedication}
              className="mt-4 rounded-2xl bg-[var(--primary)] px-5 py-3 text-sm font-semibold text-white transition hover:brightness-95"
            >
              Add Medication
            </button>

            <div className="mt-6 space-y-4">
              {medications.length > 0 ? (
                medications.map((medication) => (
                  <div
                    key={medication.id}
                    className="rounded-[24px] border border-slate-200 bg-slate-50 p-5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-xl font-bold text-slate-900">{medication.name}</p>
                        <div className="mt-2 flex flex-wrap gap-3 text-sm text-slate-600">
                          <span>{medication.dosage}</span>
                          <span>{medication.frequency}</span>
                          <span>{medication.type}</span>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => removeMedication(medication.id)}
                        className="rounded-full p-2 text-slate-400 transition hover:bg-white hover:text-slate-700"
                      >
                        <span className="material-symbols-outlined">delete</span>
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-sm text-slate-500">
                  No medications added yet. Example: Metformin, 500mg, twice daily, tablet.
                </p>
              )}
            </div>
          </section>

          <section
            ref={allergiesRef}
            className={`rounded-[28px] bg-[#ef2a1c] p-6 text-white shadow-sm transition ${
              highlightedSection === "allergies" ? "ring-2 ring-red-200" : ""
            }`}
          >
            <div className="mb-6 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/20">
                <span className="material-symbols-outlined">warning</span>
              </div>
              <div>
                <h3 className="text-2xl font-bold">Allergies</h3>
                <p className="text-sm text-red-100">Optional allergy details to avoid unsafe suggestions.</p>
              </div>
            </div>

            <div className="space-y-5">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.25em] text-red-100">
                  Drug Allergies
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {drugAllergies.length > 0 ? (
                    drugAllergies.map((allergy) => (
                      <button
                        key={allergy}
                        type="button"
                        onClick={() => removeAllergy("drug", allergy)}
                        className="rounded-full bg-white px-4 py-2 text-sm font-semibold text-red-500"
                      >
                        {allergy}
                      </button>
                    ))
                  ) : (
                    <p className="text-sm text-red-100">Example: Penicillin, Sulfa drugs.</p>
                  )}
                </div>
                <div className="mt-3 flex gap-2">
                  <input
                    type="text"
                    placeholder="Add drug allergy"
                    value={drugAllergyInput}
                    onChange={(event) => setDrugAllergyInput(event.target.value)}
                    className="w-full rounded-2xl bg-white/95 px-4 py-3 text-sm text-slate-900 outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => addAllergy("drug")}
                    className="rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-red-500"
                  >
                    Add
                  </button>
                </div>
              </div>

              <div>
                <p className="text-xs font-bold uppercase tracking-[0.25em] text-red-100">
                  Food Allergies
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {foodAllergies.length > 0 ? (
                    foodAllergies.map((allergy) => (
                      <button
                        key={allergy}
                        type="button"
                        onClick={() => removeAllergy("food", allergy)}
                        className="rounded-full bg-white px-4 py-2 text-sm font-semibold text-red-500"
                      >
                        {allergy}
                      </button>
                    ))
                  ) : (
                    <p className="text-sm text-red-100">Example: Peanuts, Shellfish.</p>
                  )}
                </div>
                <div className="mt-3 flex gap-2">
                  <input
                    type="text"
                    placeholder="Add food allergy"
                    value={foodAllergyInput}
                    onChange={(event) => setFoodAllergyInput(event.target.value)}
                    className="w-full rounded-2xl bg-white/95 px-4 py-3 text-sm text-slate-900 outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => addAllergy("food")}
                    className="rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-red-500"
                  >
                    Add
                  </button>
                </div>
              </div>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
