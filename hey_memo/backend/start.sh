#!/bin/bash
# Hey Memo — Backend Startup Script

echo "🧠 Starting Hey Memo backend..."

cd "$(dirname "$0")"

# Copy .env if not exists
if [ ! -f .env ]; then
  cp .env.example .env
  echo "⚠️  Created .env from .env.example — please fill in your API keys!"
fi

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
  echo "📦 Creating virtual environment..."
  python3 -m venv venv
fi

# Activate and install
source venv/bin/activate
pip install -r requirements.txt --quiet

# Create audio files directory
mkdir -p audio_files

echo "✅ Starting server on http://localhost:8000"
echo "📖 API docs: http://localhost:8000/docs"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
