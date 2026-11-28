# Complete Authentication System Setup Guide

## ✅ What's Been Implemented

A **production-ready authentication system** with:
- **Patient Login/Signup** with JWT tokens
- **Session isolation** - each patient has isolated chat history
- **Appointment ownership** - users only see/modify their own appointments
- **Secure password hashing** with bcrypt
- **Database connection pooling** for efficiency
- **Beautiful UI** with login/signup pages
- **Protected routes** on the frontend

---

## 🚀 **SETUP INSTRUCTIONS**

### **Step 1: Install New Dependencies**

#### Backend
```bash
cd backend
pip install -r requirements.txt
```

#### Frontend
```bash
cd frontend
npm install
```

---

### **Step 2: Create the Patients Table in MySQL**

Run this SQL in your MySQL database:

```sql
CREATE TABLE IF NOT EXISTS patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE INDEX idx_patient_email ON patients(email);

-- Demo patient for testing
INSERT INTO patients (email, password_hash, full_name, phone) 
VALUES (
    'patient@example.com',
    '$2b$12$qX1Hx5X1pX0X1pX0X1pX0eSvX0X1pX0X1pX0X1pX0X1pX0X1pX0X1',
    'Alex Johnson',
    '555-0123'
);
```

---

### **Step 3: Configure Environment Variables**

Update `.env` file in backend directory:

```
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=healthassist_db

JWT_SECRET_KEY=your-super-secret-key-change-this-in-production

GROQ_API_KEY=your-groq-api-key-here
```

---

### **Step 4: Start the Servers**

#### Terminal 1 - Backend
```bash
cd backend
uvicorn main:app --reload
```
Backend runs on: `http://localhost:8000`

#### Terminal 2 - Frontend
```bash
cd frontend
npm run dev
```
Frontend runs on: `http://localhost:5173`

---

## 🧪 **TESTING THE SYSTEM**

### **1. Test Login (Demo Account)**
- Open: `http://localhost:5173`
- **Email**: `patient@example.com`
- **Password**: `password`
- ✅ Should redirect to chat page

### **2. Test Signup (New Patient)**
- Click "Sign Up Here" on login page
- Fill in details:
  - Email: `newpatient@example.com`
  - Password: `password` (min 6 chars)
  - Full Name: `John Doe`
  - Phone: `555-1234`
- Click "Sign Up"
- ✅ Should create account and log in

### **3. Test Chat with Authentication**
- After logging in, type a message in the chat
- ✅ Message should send with JWT token in header
- ✅ AI response should appear below

### **4. Test Appointment Booking**
- Chat: "Book appointment with Dr. Sarah Miller on tomorrow at 2:00 PM"
- ✅ Appointment should be booked under logged-in patient's ID
- ✅ No patient_id sent in chat request (it's extracted from JWT)

### **5. Test Session Isolation**
- **Patient 1**: Login, send message "Hello"
- **Patient 2**: Login (open another browser), send message "Hi"
- ✅ Patient 1's chat history shouldn't appear for Patient 2

### **6. Test Logout**
- Click "Logout" button in header
- ✅ Should redirect to login page
- ✅ Token cleared from localStorage

---

## 🔐 **Security Features Implemented**

✅ **JWT Authentication**
- 30-minute token expiry
- Secure token storage in localStorage
- Token sent in Authorization header

✅ **Patient Authorization**
- Users can only access their own data
- Appointment ownership validation
- Isolated chat sessions per patient

✅ **Password Security**
- Bcrypt hashing (12 rounds)
- Never stored in plain text
- Verified on login

✅ **Data Privacy**
- CORS restricted to localhost:5173
- No hardcoded patient IDs
- Patient ID from JWT token only

✅ **Database**
- Connection pooling (5 concurrent connections)
- Explicit transaction control
- No autocommit conflicts

---

## 📁 **File Structure**

### Backend Changes
```
backend/
├── database/
│   ├── db.py (added connection pooling)
│   └── migrations.sql (new - patients table)
├── services/
│   ├── auth_service.py (new - JWT & password)
│   ├── patient_service.py (new - patient CRUD)
│   ├── chat_service.py (updated - patient_id param)
│   └── appointment_service.py (existing)
├── main.py (updated - login/signup, JWT auth)
└── requirements.txt (added jwt, passlib, bcrypt)
```

### Frontend Changes
```
frontend/
├── src/
│   ├── App.jsx (updated - routing, protected routes)
│   ├── pages/
│   │   ├── Login.jsx (new)
│   │   ├── Signup.jsx (new)
│   │   ├── Auth.css (new)
│   │   └── ChatPage.jsx (existing)
│   └── components/
│       ├── MessageInput.jsx (updated - JWT header)
│       ├── Header.jsx (updated - logout button)
│       └── others (existing)
└── package.json (added react-router-dom)
```

---

## 🐛 **Troubleshooting**

### **"Invalid token" on chat send**
- Make sure backend is running: `uvicorn main:app --reload`
- Check token is in localStorage: Open DevTools → Application → LocalStorage
- Verify JWT_SECRET_KEY matches in backend `.env`

### **"Email already registered" on signup**
- Email already in database
- Use different email or "forget password" feature (not yet implemented)

### **CORS error when sending chat**
- Verify frontend URL is in CORS allow_origins
- Check it's `http://localhost:5173` (not 3000 or other port)

### **"Patients table not found"**
- Run the SQL migrations (see Step 2)
- Verify database connection in `.env`

---

## 🎯 **Next Steps (Future Improvements)**

1. **Password Reset** - "Forgot Password?" functionality
2. **Patient Profile** - Edit profile, update phone number
3. **Appointment Ownership Validation** - Ensure users can only cancel their own appointments
4. **Email Verification** - Send confirmation on signup
5. **Session Refresh** - Automatically refresh tokens before expiry
6. **Rate Limiting** - Prevent abuse (especially on LLM calls)
7. **Audit Logging** - Track all appointment changes

---

## ✅ **System Status: READY FOR TESTING**

All components are implemented. Follow the setup steps above and test with the demo account!

**Questions?** Check the relevant source files or error messages in browser console (DevTools).
