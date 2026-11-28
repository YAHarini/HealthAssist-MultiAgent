-- Migration: Create patients table for authentication
-- Run this in your MySQL database

CREATE TABLE IF NOT EXISTS patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Create index on email for faster lookups
CREATE INDEX idx_patient_email ON patients(email);

-- Demo patient (email: patient@example.com, password: password)
INSERT INTO patients (email, password_hash, full_name, phone) 
VALUES (
    'patient@example.com',
    '$pbkdf2-sha256$29000$HyC5HU2ed3CriRA7R/FwMw$S9T933O8rz4zSVwJbX3ZbOk7xvzq8oDEkI2Th7B3Fsg',
    'Alex Johnson',
    '555-0123'
) ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash), full_name=VALUES(full_name), phone=VALUES(phone);
