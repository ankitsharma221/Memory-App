@echo off
echo 🧠 Starting Hey Memo backend...

cd /d "%~dp0"

if not exist .env (
  copy .env.example .env
  echo ⚠️  Created .env — please fill in your API keys before running!
  pause
  exit
)

if not exist venv (
  echo 📦 Creating virtual environment...
  python -m venv venv
)

call venv\Scripts\activate
pip install -r requirements.txt --quiet

if not exist audio_files mkdir audio_files

echo ✅ Starting server on http://localhost:8000
echo 📖 API docs: http://localhost:8000/docs
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
