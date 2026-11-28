# HealthAssist AI — Multi-Agent Healthcare Assistant

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![AutoGen](https://img.shields.io/badge/Microsoft%20AutoGen-0.7.5-0078D4?style=for-the-badge)](https://microsoft.github.io/autogen/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-v4-38B2AC?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![MySQL](https://img.shields.io/badge/MySQL-Connection%20Pool-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![JWT](https://img.shields.io/badge/Auth-JWT%20%2B%20PBKDF2-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white)](https://jwt.io/)

**HealthAssist AI** is a full-stack, multi-agent healthcare assistant built with **Microsoft AutoGen (`autogen-agentchat`)**, **FastAPI**, **React 19**, and **MySQL**. Instead of relying on a single monolithic prompt, a planner coordinator dynamically routes patient requests across four specialized AI agents—handling **symptom triage**, **medication Q&A**, **real-time doctor appointment management**, and **emergency safety guidance**—with strict clinical guardrails, JWT-authenticated session isolation, and a privacy-first transient medical profile.

---

## Why This Project Stands Out

- **Planner-Led Multi-Agent Orchestration**: Uses AutoGen's `PlannerAgent` + `AgentTool` pattern (`return_value_as_last_message=True`) to isolate responsibilities across four domain-specific agents powered by Groq's OpenAI-compatible inference endpoint (`openai/gpt-oss-120b`).
- **Clinical & Safety Guardrails by Design**:
  - `SymptomAgent` runs urgency triage (`routine` / `urgent` / `emergency`) and is explicitly constrained from diagnosing or recommending medications in symptom-only conversations.
  - `MedicationAgent` cross-checks transient drug allergies and current medications before offering cautious educational guidance.
  - `EmergencyAgent` interrupts routine flows to deliver immediate, scenario-specific safety steps (chest pain, heavy bleeding, fainting).
  - `AppointmentAgent` enforces explicit user intent before cancelling or modifying bookings (e.g., declining an alternative slot never cancels an existing appointment).
- **End-to-End Scheduling Integrity**: Natural-language date/time parsing (`dateparser`), doctor schedule/working-day validation, double-booking prevention, cancelled-slot reuse, atomic rescheduling, and 45-day next-availability lookahead backed by a pooled MySQL database.
- **Privacy-First Medical Profile**: Patients can optionally enter demographics (with live BMI calculation), conditions, active medications, and drug/food allergies in the UI. This context enhances chat responses in-session and is **never persisted to the database**.
- **Production-Minded Security**: `HS256` JWT authentication, `pbkdf2_sha256` password hashing, per-patient isolated chat memory (`patient_{id}`), and strict ownership checks on appointment endpoints.

---

## System Architecture

```mermaid
flowchart LR
    UI["React 19 + Vite + Tailwind v4<br/>(Chat, Medical Profile, Emergency, Appointments)"]
    API["FastAPI Backend<br/>(JWT Auth, Validation, REST Endpoints)"]
    CHAT["Chat Service & Session Memory<br/>(Per-Patient History + Transient Profile Context)"]
    PLANNER["PlannerAgent<br/>(AutoGen Coordinator)"]
    SYM["SymptomAgent<br/>Triage & Self-Care"]
    MED["MedicationAgent<br/>Dosage, Side Effects & Allergy Check"]
    APP["AppointmentAgent<br/>Doctor Search, Availability & Booking"]
    EMG["EmergencyAgent<br/>Immediate Safety Guidance"]
    FMT["Response Formatter<br/>(Structured JSON -> Natural Language)"]
    DB[("MySQL Pool<br/>patients, doctors, appointments")]
    GROQ["Groq LLM API<br/>(openai/gpt-oss-120b)"]

    UI -->|"JWT Bearer + Message + Optional Profile"| API
    API --> CHAT
    CHAT --> PLANNER
    PLANNER --> GROQ
    PLANNER -->|"AgentTool"| SYM
    PLANNER -->|"AgentTool"| MED
    PLANNER -->|"AgentTool"| APP
    PLANNER -->|"AgentTool"| EMG
    APP --> DB
    API --> DB
    PLANNER --> FMT
    FMT --> API
    API --> UI
```

---

## Multi-Agent Design & Capabilities

| Agent | Role | Tools Equipped | Key Guardrails |
| :--- | :--- | :--- | :--- |
| **`PlannerAgent`** | Intent classification & single-specialist delegation (`max_tool_iterations=1`) | `AgentTool` wrappers for all 4 specialist agents | Never answers medical queries directly; prioritizes the latest message while resolving short follow-ups from session context. |
| **`SymptomAgent`** | Non-emergency symptom understanding & preliminary care | `tool_get_patient_context`, `tool_assess_symptom_urgency` | No definitive diagnoses; strictly prohibited from suggesting OTC/prescription medicines on symptom-only queries. |
| **`MedicationAgent`** | Medication usage, general adult dosing, side effects & precautions | `tool_get_patient_context`, `tool_check_medication_context` | Cross-references transient drug allergies & active meds; frames advice as educational, not a prescription. |
| **`AppointmentAgent`** | Natural-language doctor lookup, availability, booking, rescheduling & cancellation | 10 structured DB & schedule tools (`find_doctor_by_name`, `find_doctors_by_specialty`, `check_doctor_availability`, `get_next_doctor_availability`, `book_appointment`, `get_patient_appointments`, `reschedule_*`, `cancel_*`) | Never invents slots; enforces future dates/times; never cancels an appointment unless explicitly requested. |
| **`EmergencyAgent`** | Rapid response for life-threatening or urgent symptoms | `tool_get_patient_context`, `tool_get_emergency_guidance` | Scenario-specific immediate action steps (chest pain, heavy bleeding, fainting); halts routine booking/med advice. |

---

## Key Features

### Frontend Experience (`frontend/`)
- **Multi-View Workspace**: Seamless switching between **Current Chat**, **My Medical Profile**, and **Emergency** mode via a persistent sidebar.
- **Smart Chat Interface**:
  - **Quick Actions** (`Symptom Check`, `Book Appt.`, `Meds Q&A`, `Emergency`) for one-click prompt dispatch.
  - **Global Search Bar** that jumps to and highlights matching chat messages, medical profile sections, or first-aid cards.
  - **Session Reset (`New Chat`)** synchronized with backend `POST /chat/reset`.
- **Interactive Appointment Widget**:
  - Displays the patient's next upcoming appointment in the right sidebar with a live notification indicator in the header.
  - **Reschedule Modal** dynamically loads doctor-specific working days and unbooked time slots from `/doctors/{doctor_id}/availability`.
  - **Cancel Modal** with explicit confirmation.
- **My Medical Profile (Transient Context)**:
  - Tracks Age, Gender, Blood Group, Height/Weight (auto-computes **BMI**), Medical Conditions, Current Medications/Injections, and Drug/Food Allergies.
  - Clear banner and one-click **Clear Profile** action emphasizing zero database persistence.
- **Emergency Mode**: Quick-dial reference cards (`108` Ambulance, `100` Police, `101` Fire), responder readiness notes, and step-by-step first-aid guides (burns, bleeding, fainting).
- **Patient Account Management**: JWT-protected `/chat` route, Login/Signup pages with validation & demo credentials, and an interactive **Settings Modal** (`PUT /patient/profile`).

### Backend Engineering (`backend/`)
- **Natural-Language Date & Time Normalization** (`utils/date_parser.py`): Resolves `"today"`, `"tomorrow"`, `"day after tomorrow"`, partial dates, and 24h/12h times into standardized formats (`%Y-%m-%d` and `%I:%M %p`).
- **Deterministic Response Formatting** (`utils/response_formatter.py`): Converts structured agent/tool payloads (`doctor_search`, `specialty_search`, `doctor_availability`, `next_doctor_availability`, `appointment_booked`, `appointment_list`, `appointment_rescheduled`, `slot_unavailable`, `appointment_cancelled`, `error`) into clean patient-facing responses and strips raw tool-call markup.
- **Pooled MySQL Persistence** (`database/db.py`): Uses `MySQLConnectionPool` (`pool_size=5`) with explicit transaction commits and dictionary cursors.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Multi-Agent Framework** | Microsoft AutoGen (`autogen-agentchat==0.7.5`, `autogen-ext[openai]==0.7.5`) |
| **LLM Inference** | Groq OpenAI-compatible API (`openai/gpt-oss-120b`) |
| **Backend API** | FastAPI, Uvicorn, Pydantic, `dateparser`, `python-dotenv` |
| **Authentication** | `python-jose[cryptography]` (HS256 JWT, 30-min expiry), `passlib` (`pbkdf2_sha256`) |
| **Database** | MySQL (`mysql-connector-python` with connection pooling) |
| **Frontend** | React 19, Vite 7, React Router v6, Tailwind CSS v4, Axios |

---

## Project Structure

```text
AutoGen_Multi-Agent/
├── AUTHENTICATION_SETUP.md         # Detailed authentication setup & testing guide
├── backend/
│   ├── main.py                     # FastAPI app, CORS, JWT dependency & REST endpoints
│   ├── requirements.txt            # Python dependencies
│   ├── agents/
│   │   └── autogen_team.py         # PlannerAgent, 4 specialist agents & 14 agent tools
│   ├── database/
│   │   ├── db.py                   # MySQL connection pool & cursor helpers
│   │   └── migrations.sql          # Patients table migration & demo user seed
│   ├── memory/
│   │   └── session_memory.py       # Per-patient isolated conversation & context store
│   ├── services/
│   │   ├── appointment_service.py  # Slot validation, booking, rescheduling & 45-day lookahead
│   │   ├── auth_service.py         # JWT creation/verification & PBKDF2 password hashing
│   │   ├── chat_service.py         # Medical profile context builder & chat orchestration
│   │   ├── doctor_service.py       # Doctor directory queries
│   │   ├── llm_service.py          # Direct Groq client helper
│   │   └── patient_service.py      # Patient registration, authentication & profile CRUD
│   └── utils/
│       ├── date_parser.py          # Natural-language date & time parsing
│       └── response_formatter.py   # Structured payload -> natural language formatter
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx                 # Router & ProtectedRoute guard
        ├── pages/
        │   ├── Login.jsx           # Patient sign-in + demo credentials
        │   ├── Signup.jsx          # Patient registration with validation
        │   ├── ChatPage.jsx        # Main workspace layout & cross-view search routing
        │   └── Auth.css
        └── components/
            ├── Header.jsx          # Global search, appointment notification bell, logout
            ├── LeftSidebar.jsx     # View navigation, New Chat, HealthTipCard, Settings
            ├── RightSidebar.jsx    # QuickActions + AppointmentWidget
            ├── ChatMessages.jsx    # Scrollable conversation & search highlighting
            ├── MessageInput.jsx    # Chat submission with transient medical_profile payload
            ├── MessageBubble.jsx   # User/Assistant bubbles with search highlight
            ├── AppointmentWidget.jsx # Next appointment card + Reschedule/Cancel modals
            ├── MedicalProfilePanel.jsx # Optional transient profile & BMI calculator
            ├── EmergencyPanel.jsx  # Emergency numbers & first-aid instructions
            ├── SettingsModal.jsx   # Update patient name, email & phone
            ├── QuickActions.jsx    # One-click prompt buttons
            ├── ChatHeader.jsx
            ├── HealthTipCard.jsx
            └── ActivityTracker.jsx
```

---

## REST API Overview

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Backend health check |
| `POST` | `/auth/signup` | Public | Register a new patient and return a JWT |
| `POST` | `/auth/login` | Public | Authenticate patient and return a JWT |
| `GET` | `/doctors` | Public | List all doctors in the directory |
| `POST` | `/chat` | JWT | Send a message (+ optional `medical_profile`) to the AutoGen team |
| `POST` | `/chat/reset` | JWT | Clear in-memory conversation state for the authenticated patient |
| `GET` | `/patient/profile` | JWT | Retrieve authenticated patient profile |
| `PUT` | `/patient/profile` | JWT | Update full name, email, and phone |
| `GET` | `/doctors/{doctor_id}/availability` | JWT | Get doctor slots (`slots`, `all_slots`, `is_available_day`) for a date |
| `GET` | `/appointments` | JWT | List upcoming booked appointments for the authenticated patient |
| `POST` | `/appointments/book` | JWT | Book an appointment slot |
| `POST` | `/appointments/reschedule` | JWT | Reschedule a patient-owned appointment |
| `POST` | `/appointments/cancel` | JWT | Cancel a patient-owned appointment |

---

## Local Setup & Installation

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**
- **MySQL 8.0+**
- A **Groq API Key** ([console.groq.com](https://console.groq.com))

### 1. Database Setup (MySQL)

Create the database and run [`backend/database/migrations.sql`](backend/database/migrations.sql) to create the `patients` table and seed the demo patient:

```sql
CREATE DATABASE IF NOT EXISTS healthassist_db;
USE healthassist_db;
```

Run the contents of `backend/database/migrations.sql`, and ensure your `doctors` and `appointments` tables exist with the schema expected by the services:

```sql
CREATE TABLE IF NOT EXISTS doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    specialty VARCHAR(255) NOT NULL,
    hospital VARCHAR(255) NOT NULL,
    available_days VARCHAR(100) NOT NULL,   -- e.g. 'Mon,Tue,Wed,Thu,Fri'
    available_slots VARCHAR(255) NOT NULL   -- e.g. '10:00 AM,11:30 AM,2:30 PM,4:00 PM'
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Booked',
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)
);
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` with your configuration:

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=healthassist_db

JWT_SECRET_KEY=your-super-secret-jwt-key
GROQ_API_KEY=your-groq-api-key
```

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Backend runs at **`http://localhost:8000`** (interactive Swagger docs at `http://localhost:8000/docs`).

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **`http://localhost:5173`**.

---

## Quick Test Walkthrough

1. Open **`http://localhost:5173`** and sign in with the seeded demo account (or create a new patient on `/signup`):
   - **Email**: `patient@example.com`
   - **Password**: `password`
2. Try prompts across each specialized agent:
   - **Symptom Triage**: `"I have a mild fever and headache since morning"` *(returns non-prescriptive self-care & red-flag guidance)*
   - **Medication Q&A**: `"What is the adult dosage and precautions for paracetamol?"` *(checks transient profile allergies & current meds)*
   - **Appointments**: `"Find a cardiologist"`, `"Check Dr. Sarah's availability tomorrow"`, `"Book an appointment tomorrow at 2:30 PM"`
   - **Emergency**: `"I have severe chest pain"` *(triggers immediate safety instructions)*
3. Open **My Medical Profile** to add an allergy or current medication, then ask a medication question to see context-aware safety warnings in action.

---

> **Disclaimer**: HealthAssist AI is an educational & software engineering demonstration of multi-agent orchestration. It does not provide medical diagnoses or replace professional clinical care.
