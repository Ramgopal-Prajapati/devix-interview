# DeviX Interview Platform

> **"Prepare for Your Career. Start Today."**  
> AI Interviewer: **DeviX**

An intelligent, production-ready, AI-powered interview preparation web platform where students, freshers, job seekers, and working professionals practice realistic HR, technical, role-based, project-based, behavioral, and practical coding interviews with an interactive AI voice interviewer.

---

## 1. System Architecture & Relational Design

DeviX is built with a decoupled architecture separating Django presentation layers, business logic, and AI inference providers:

```
+-----------------------------------------------------------------------------------+
|                                 CLIENT LAYER                                      |
|   HTML5 Semantic Templates + Custom Responsive CSS (Dark Theme) + Vanilla ES6 JS  |
|   Web Speech API (SpeechRecognition + SpeechSynthesis) + Chart.js + Canvas Visuals|
+-----------------------------------------------------------------------------------+
                                         |
                                (HTTP / REST APIs)
                                         v
+-----------------------------------------------------------------------------------+
|                                 DJANGO BACKEND                                    |
|   11 Modular Apps:                                                                |
|   - accounts: Custom User (email unique), UserProfile, UserConsent, Auth Views    |
|   - core: Public Homepage, Features, About, Privacy, Terms, Global Context        |
|   - dashboard: Student Dashboard, Aggregated Metrics, Trajectory Visuals          |
|   - question_bank: JobRole (34+), Skill (27+), Question Bank, Curated Rubrics     |
|   - interviews: Wizard Setup, Live Voice Room, Scoring Engine, PDF Generation    |
|   - ai_engine: Provider Abstraction, Gemini / Ollama / Deterministic Fallbacks    |
|   - progress: SkillPerformance Tracking, Mastery Trends, Adaptive Feedback        |
|   - courses: Free/Paid Course Catalog, Lesson Progress, Syllabus Outline          |
|   - payments: Sandbox Payment Verification & Enrollment Security                  |
|   - mainadmin: Dedicated /mainadmin/ Control Center, User Ops, Audit Logging      |
|   - notifications: In-App Event & Reminders Dispatch System                       |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                                 DATABASE LAYER                                    |
|   Normalized ORM Models (24 entities): SQLite (Development) / PostgreSQL (Prod)  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                                AI INFERENCE LAYER                                 |
|   - Google Gemini API (Free-tier gemini-1.5-flash)                                |
|   - Ollama (Local open-weight LLMs like Llama 3)                                  |
|   - RuleBasedFallbackProvider (100% Offline NLP, Rubric Grading & Syntax Parsing) |
+-----------------------------------------------------------------------------------+
```

---

## 2. Technology Stack

- **Frontend**: HTML5, CSS3 Custom Theme (Dark Navy `#070a14`, Indigo, Purple, Cyan, Subtle Gold), Vanilla ES6+ JavaScript, Chart.js, Font Awesome 6 Icons, Web Speech API.
- **Backend**: Python 3.10+, Django 5.0+, Django REST Framework.
- **Database**: SQLite (Local Dev) / PostgreSQL (Production).
- **PDF Generation**: ReportLab.
- **Static Asset Serving**: WhiteNoise.

---

## 3. Directory Structure

```
devix_interview_platform/
├── accounts/               # Custom User, Profiles, Security & Auth Views
├── ai_engine/              # LLM Provider Adapters, Adaptive Engine & Telemetry
├── core/                   # Public Pages, Global Context Processors & Shared Views
├── courses/                # Course Catalog, Lessons, Progress & Sandbox Checkout
├── dashboard/              # Student Dashboard & Performance Visualizations
├── devix_project/          # Django Project Configuration (settings.py, urls.py)
├── interviews/             # Live Room, Wizard, Evaluation & ReportLab PDF Generator
├── mainadmin/              # Dedicated /mainadmin/ Portal, Roles, Skills, Audit Logs
├── notifications/          # In-app alerts and notifications
├── payments/               # Payment Transactions and Sandbox Records
├── progress/               # Candidate Skill Performance models
├── question_bank/          # Job Roles, Skills, Questions and Seeder Commands
├── static/
│   ├── css/main.css        # Master Dark Navy / Purple / Cyan Theme
│   └── js/
│       ├── main.js         # Navigation, toast dismissals, mobile toggles
│       └── voice_interviewer.js # SpeechRecognition, SpeechSynthesis & State Machine
├── staticfiles/            # WhiteNoise production collected assets
├── templates/              # HTML5 Templates across all 11 modules
├── .env.example            # Configuration placeholders
├── .gitignore              # Ignored files
├── manage.py               # Django Management CLI
├── requirements.txt        # Production Dependencies
└── README.md               # Complete System Documentation
```

---

## 4. Quick Start & Local Setup

### Step 1: Clone or Enter Project Directory
```powershell
cd C:\Users\HP\.gemini\antigravity\scratch\devix_interview_platform
```

### Step 2: Create and Activate Virtual Environment
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Environment Variables Setup
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
*(Optional)* Add your Google Gemini API Key in `.env`:
```env
ACTIVE_AI_PROVIDER=GEMINI
GEMINI_API_KEY=your-actual-gemini-key
GEMINI_MODEL=gemini-3.8-flash
```
*Note: If no API key is provided, the platform automatically utilizes the built-in deterministic `RuleBasedFallbackProvider`.*

### Step 5: Run Database Migrations
```bash
python manage.py migrate
```

### Step 6: Seed Roles, Skills, Question Bank & Courses
```bash
python manage.py seed_demo_data
```

### Step 7: Bootstrap Initial Administrator (Local / Deployment Env Only)
Configure administrator credentials via environment variables (never commit real credentials to Git):
```bash
# Set INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD in your local .env or hosting dashboard
python manage.py bootstrap_admin
```

### Step 8: Start the Local Development Server
```bash
python manage.py runserver
```
Visit **http://127.0.0.1:8000/** in your browser.

---

## 5. Main Route Index

| Route | Description | Permissions |
|---|---|---|
| `/` | Public Homepage (Hero, Avatar, How it works, Roles, Testimonials) | Public |
| `/features/` | Platform Architecture & 6-Section Interview Structure | Public |
| `/about/` | DeviX Story and Ethical AI Principles | Public |
| `/privacy/` | Audio transparency and Data Isolation Policy | Public |
| `/terms/` | Terms of Service & Practice Outcome Disclaimer | Public |
| `/register/` | 12+ Char Password Validated Candidate Registration | Public |
| `/login/` | Candidate Email & Password Sign In | Public |
| `/dashboard/` | Student Live Analytics Dashboard (Chart.js) | Authenticated |
| `/performance/` | Deep Analytics, Section Scores & AI Action Plan | Authenticated |
| `/interview/setup/` | 5-Step Adaptive Interview Configuration Wizard | Authenticated |
| `/interview/<id>/` | DeviX AI Conversational Voice Simulation Room | Candidate (Owner) |
| `/interview/<id>/report/` | Comprehensive Evaluation Report & Transcripts | Candidate (Owner) |
| `/interview/<id>/pdf/` | ReportLab Generated PDF Download | Candidate (Owner) |
| `/interview/history/` | Candidate Past Session History & Actions | Authenticated |
| `/courses/` | Free & Premium Learning Course Catalog | Public |
| `/courses/<slug>/` | Course Syllabus and Curriculum Outline | Public |
| `/courses/<slug>/lessons/<order>/` | Interactive Lesson Reading & Progress Marker | Enrolled User |
| `/courses/my-learning/` | Student Enrolled Courses Dashboard | Authenticated |
| `/mainadmin/` | Dedicated Administrator Control Center | Staff / Superuser |
| `/mainadmin/login/` | Dedicated Administrator Portal Login | Staff / Superuser |
| `/mainadmin/users/` | User Directory & Account Suspension Controls | Staff / Superuser |
| `/mainadmin/interviews/` | Full Interview Session Audit & Inspector | Staff / Superuser |
| `/mainadmin/questions/` | Question Bank Repository & Section Filter | Staff / Superuser |
| `/mainadmin/questions/create/` | Add New Reusable Question to Bank | Staff / Superuser |
| `/mainadmin/roles/` | Manage Supported Job Roles | Staff / Superuser |
| `/mainadmin/skills/` | Manage Skill Competency Tags | Staff / Superuser |
| `/mainadmin/courses/` | Publish Courses & Configure Pricing | Staff / Superuser |
| `/mainadmin/settings/` | Switch Active LLM Provider (Gemini / Ollama / Rules) | Staff / Superuser |
| `/mainadmin/audit-logs/` | Immutable Administrator Security Audit Trail | Staff / Superuser |

---

## 6. DeviX Voice AI Room & State Machine

The voice interview room is orchestrated by `static/js/voice_interviewer.js` implementing a conversational state machine:

1. **State `GREETING_1`**: DeviX welcomes the candidate verbally: *"Hey {name}! Welcome to DeviX Interview Platform. How are you doing today?"*
2. **State `WAITING_CANDIDATE_GREETING_1`**: Microphone activates automatically. Candidate responds naturally.
3. **State `GREETING_2`**: DeviX acknowledges naturally: *"I am doing great! Thank you for asking... Are you ready to begin?"*
4. **State `WAITING_CANDIDATE_READY`**: Candidate confirms readiness.
5. **State `QUESTION_ACTIVE`**: DeviX reads question aloud, activates soundwaves, then listens to candidate answer.
6. **State `EVALUATING`**: Dispatches candidate transcript and/or code submission to backend REST API, evaluates answer against rubric, updates `SkillPerformance`, returns real-time feedback, and advances to the next question.
7. **Fallback**: If microphone access is denied or unsupported, candidates can type answers directly or write code in the built-in syntax sandbox.

---

## 7. Running Automated Tests

Run the full automated test suite covering authentication, password complexity, user data isolation, adaptive selection, report generation, and payment verification:

```bash
python manage.py test
```

All 13 tests execute and verify clean isolation, security, and rubric calculation.

---

## 8. Free-Tier Production Deployment (Render.com)

This repository includes `render.yaml` and `build.sh` for one-click Blueprint deployment on Render:

1. Push the repository to GitHub (`.env`, `.dev_secret_key`, and `db.sqlite3` remain excluded by `.gitignore`).
2. In Render, create a **Blueprint** (using `render.yaml`) or a **Web Service** + **PostgreSQL** database with build command `./build.sh` and start command:
   ```bash
   gunicorn devix_project.wsgi:application --bind 0.0.0.0:$PORT
   ```
3. Set private environment variables in Render Dashboard:
   - `SECRET_KEY` (auto-generated by `render.yaml`)
   - `DATABASE_URL` (auto-wired by `render.yaml`)
   - `GEMINI_API_KEY` (your Gemini API key)
   - `INITIAL_ADMIN_EMAIL` and `INITIAL_ADMIN_PASSWORD` (for initial admin creation during `build.sh`)
