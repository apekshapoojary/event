# Event Management & Digital Credentialing System: Workflow & Flowcharts

This document details the functional workflows and technical flowcharts of the application. It is designed to help explain the architecture, student experience, and administrative features of the platform to clients or stakeholders.

---

## 1. System Architecture Overview

The application is built on a modern, decoupled Flask-based architecture backed by a MongoDB database. The core components of the system interact as shown below:

```mermaid
graph TD
    classDef client fill:#38bdf8,stroke:#0369a1,stroke-width:2px,color:#fff;
    classDef server fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef db fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef third fill:#a855f7,stroke:#6b21a8,stroke-width:2px,color:#fff;

    Student["Student (Frontend Web UI)"]:::client
    Admin["Admin / Organizer (Web Dashboard & QR Scanner)"]:::client
    Flask["Flask Application Server (Backend Routes)"]:::server
    MongoDB[("MongoDB Database<br>(Users, Events, Registrations)")]:::db
    EmailService["SMTP Mail Service (Gmail SMTP)"]:::third
    PDFService["ReportLab PDF Certificate Engine"]:::third
    QRService["QR Code Generator (qrcode API)"]:::third

    Student -->|Register / Login / Self-Mark| Flask
    Admin -->|Manage Events / Scan QR / Export Lists| Flask
    Flask -->|CRUD Operations| MongoDB
    Flask -->|Generate PDF Certificate| PDFService
    Flask -->|Generate Entry QR| QRService
    Flask -->|Send Confirmation & Certificate Emails| EmailService
```

---

## 2. Core Workflows & Journeys

The system handles the entire lifecycle of an event from creation to attendance marking and instant credentialing. Here are the three main workflows:

### A. Student Registration & Entry Pass Flow
When a student registers for an event, the system logs their details, generates a unique entry pass QR code containing a secure verification URL, and sends a confirmation email.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant WebUI as Frontend Web UI
    participant Backend as Flask App Server
    participant DB as MongoDB
    participant QR as QR Generator
    participant Mail as SMTP Mailer

    Student->>WebUI: Browse Events & Click Register
    WebUI->>Student: Display Registration Form
    Student->>WebUI: Submit Name, Email, Class & Contact
    WebUI->>Backend: POST /register/<event_id>
    Backend->>DB: Check for Existing Registration
    alt Already Registered
        DB-->>Backend: Duplicate found
        Backend-->>WebUI: Show Error ("Already Registered")
        WebUI-->>Student: Alert message
    else New Registration
        Backend->>DB: Create Registration Record (attendance=False)
        Backend->>QR: Generate Unique Verification URL QR Code
        QR-->>Backend: Save QR Image (static/uploads/qr_[reg_id].png)
        Backend->>DB: Update Registration with QR Image Path
        Backend->>Mail: Trigger Confirmation Email
        Mail-->>Student: Email with Event Details & Entry Info
        Backend-->>WebUI: Redirect to Student Dashboard
        WebUI-->>Student: Display Entry Pass with QR Code
    end
```

---

### B. Event-Day Attendance Verification (Dual-Method)
The platform supports two secure, high-efficiency options for marking attendance on the day of the event:

#### Method 1: Student Self-Scan (Decentralized)
The organizer projects the dynamically generated Event QR code on a screen at the venue. Students log in, scan it, and mark themselves present.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    actor Organizer
    participant Projector as Venue Screen
    participant WebUI as Student Mobile Browser
    participant Backend as Flask App Server
    participant DB as MongoDB
    participant PDF as PDF Engine

    Organizer->>Backend: Request Day-of-Event QR
    Backend->>Organizer: Serve Dynamically Generated Event QR
    Organizer->>Projector: Project Event QR at Venue
    Student->>Projector: Scan QR using Mobile Camera
    Student->>WebUI: Access /mark_attendance_self/<event_id>
    WebUI->>Backend: Request Attendance Update (Session Active)
    Backend->>DB: Validate Event Date (Must be today) & User Registration
    alt Validation Successful
        Backend->>DB: Set attendance = True
        Backend->>PDF: Pre-generate Certificate PDF
        PDF-->>Backend: Save PDF (static/uploads/cert_[reg_id].pdf)
        Backend-->>WebUI: Redirect to success verification screen
        WebUI-->>Student: Display green checkmark & "Download Certificate"
    else Validation Failed
        Backend-->>WebUI: Show Error (e.g. "Wrong Day" or "Not Registered")
        WebUI-->>Student: Display error alert
    end
```

#### Method 2: Organizer Scanning Entry Pass (Centralized)
Students present their personal entry pass QR codes (from their dashboards or emails) at the entrance. The organizer scans them using the web-based scanner.

```mermaid
sequenceDiagram
    autonumber
    actor Student
    actor Organizer
    participant ScanUI as Organizer Scanner Page
    participant Backend as Flask App Server
    participant DB as MongoDB
    participant PDF as PDF Engine

    Student->>Organizer: Show Entry Pass QR (Mobile/Print)
    Organizer->>ScanUI: Scan Student's QR using Web Camera
    ScanUI->>Backend: POST /admin/mark_attendance (reg_id)
    Backend->>DB: Fetch Registration & Set attendance = True
    Backend->>PDF: Generate Certificate PDF
    PDF-->>Backend: Save PDF
    Backend-->>ScanUI: Return JSON Success (Student Name, Event Title)
    Organizer->>ScanUI: See green confirmation toast & hear sound
    Student-->>Organizer: Allowed entry to venue
```

---

### C. Digital Credentialing & Reporting Flow
Once attendance is verified, the credentialing engine automates validation, generation, and reporting.

```mermaid
graph TD
    classDef process fill:#f3f4f6,stroke:#374151,stroke-width:2px;
    classDef output fill:#dbeafe,stroke:#2563eb,stroke-width:2px;

    Attendance[Student Attendance Marked Present]:::process
    
    Attendance --> SelfDownload[Student Dashboard Download]:::process
    Attendance --> AdminBulk[Admin Dashboard Management]:::process
    
    SelfDownload --> GenCert[ReportLab generates PDF with Custom Template]:::process
    GenCert --> PDFFile[Downloadable PDF Certificate]:::output
    
    AdminBulk --> ExportXLS[Export Attendance List to Excel]:::output
    AdminBulk --> ExportPDF[Export Attendance List to PDF]:::output
    AdminBulk --> EmailCert[Email PDF Certificates in Bulk]:::output
```

---

## 3. Data Flow and Database Schema Reference

The system keeps data synchronized across three main MongoDB collections:

### 1. `users`
*   `_id`: Object ID
*   `name`: Student or Admin Name
*   `email`: Email Address
*   `password`: Hashed Password (Bcrypt)
*   `role`: `student`, `admin`, or `organizer`

### 2. `events`
*   `_id`: Object ID
*   `title`: Event Title
*   `date`: YYYY-MM-DD
*   `time`: HH:MM
*   `venue`: Location
*   `description`: Event Details
*   `coordinator`: Name of Faculty/Student Organizer
*   `reg_start`: YYYY-MM-DD
*   `reg_deadline`: YYYY-MM-DD
*   `organizer_id`: Link to the creating Admin/Organizer

### 3. `registrations`
*   `_id`: Object ID
*   `event_id`: Reference to `events._id`
*   `name`: Student Name
*   `email`: Student Email
*   `class_name`: Class / Department
*   `section`: Section Group
*   `phone`: Mobile Number
*   `attendance`: Boolean flag (`True` / `False`)
*   `qr_code`: Path to generated Entry Pass QR PNG
*   `timestamp`: Registration Timestamp
