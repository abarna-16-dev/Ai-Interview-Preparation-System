# AI Interview Practice App

A Flask-based AI-powered interview practice web application.

---

## Prerequisites

- **Python 3.10 or higher** → Download from [python.org](https://www.python.org/downloads/)
  - ✅ During installation, check **"Add Python to PATH"**
- An **OpenRouter API key** → Get one free at [openrouter.ai](https://openrouter.ai)

---

## Setup & Run on Windows

### Step 1 — Extract the zip
Right-click `ai_interview_simple.zip` → **Extract All** → choose a folder (e.g., Desktop)

### Step 2 — Open Command Prompt in the project folder
1. Open the extracted `ai_interview_simple` folder in File Explorer
2. Click the address bar at the top, type `cmd`, and press **Enter**

### Step 3 — Create a virtual environment
```cmd
python -m venv venv
```

### Step 4 — Activate the virtual environment
```cmd
venv\Scripts\activate
```
You should see `(venv)` appear at the start of the command prompt line.

### Step 5 — Install dependencies
```cmd
pip install -r requirements.txt
```

### Step 6 — Set up environment variables
1. Make a copy of `.env.example` and rename it to `.env`
2. Open `.env` in Notepad and fill in your values:
```
OPENROUTER_API_KEY=your_actual_api_key_here
SECRET_KEY=any_random_string_like_abc123xyz
```

### Step 7 — Run the app
```cmd
python app.py
```

### Step 8 — Open in browser
Go to: **http://127.0.0.1:5000**

---

## Stopping the App
Press `Ctrl + C` in the Command Prompt window.

## Running Again Later
Every time you come back, just repeat Steps 2, 4, and 7:
```cmd
venv\Scripts\activate
python app.py
```

---

## Project Structure
```
ai_interview_simple/
├── app.py              # Main application entry point
├── models.py           # Database models
├── extensions.py       # Flask extensions
├── ai_service.py       # AI integration logic
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── blueprints/         # Route handlers
│   ├── auth.py         # Login / Register
│   ├── main.py         # Dashboard
│   ├── resume.py       # Resume upload
│   ├── practice.py     # Interview practice
│   └── score.py        # Scoring
├── templates/          # HTML pages
└── static/             # CSS and JavaScript
```
