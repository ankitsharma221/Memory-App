# 🧠 Hey Memo — Your Jarvis-Style Personal Memory Assistant

> *"Hey Memo, remind me tomorrow I have a client meeting at 3pm, high priority"*

Hey Memo is a full-stack AI assistant that:
- Understands natural language (voice or text)
- Manages your tasks by priority
- Sends WhatsApp reminders (text + voice notes)
- Speaks back to confirm what you said
- Shows upcoming tasks on your phone home screen widget

---

## 📁 Project Structure

```
hey_memo/
├── backend/                  ← Python FastAPI server
│   ├── app/
│   │   ├── api/
│   │   │   ├── tasks.py      ← Task CRUD + NLP endpoint
│   │   │   └── whatsapp.py   ← Two-way WhatsApp webhook
│   │   ├── core/
│   │   │   ├── config.py     ← Settings from .env
│   │   │   └── database.py   ← SQLite async setup
│   │   ├── models/
│   │   │   └── task.py       ← Task SQLAlchemy model
│   │   ├── scheduler/
│   │   │   └── reminder_scheduler.py  ← Fires reminders every minute
│   │   ├── services/
│   │   │   ├── nlp_service.py        ← Gemini AI parser
│   │   │   └── whatsapp_service.py   ← Twilio + gTTS voice notes
│   │   └── main.py           ← FastAPI app entry point
│   ├── requirements.txt
│   ├── .env.example          ← Copy to .env and fill in keys
│   ├── start.sh              ← Linux/Mac startup
│   └── start.bat             ← Windows startup
│
└── flutter_app/              ← Flutter mobile app
    ├── lib/
    │   ├── main.dart          ← App entry point
    │   ├── models/
    │   │   └── task_model.dart
    │   ├── services/
    │   │   ├── api_service.dart   ← HTTP calls to backend
    │   │   └── task_provider.dart ← State management
    │   ├── screens/
    │   │   ├── home_screen.dart   ← Priority dashboard
    │   │   └── search_screen.dart ← Search memories
    │   └── widgets/
    │       ├── voice_input_sheet.dart  ← Voice + TTS input
    │       └── task_tile.dart          ← Task card with swipe actions
    ├── android/app/src/main/res/
    │   ├── layout/memo_widget_layout.xml  ← Home screen widget UI
    │   └── xml/memo_widget_info.xml       ← Widget config
    └── pubspec.yaml
```

---

## 🚀 Quick Start

### Step 1 — Get API Keys (all free)

| Service | Where | Cost |
|---------|-------|------|
| **Gemini AI** | [aistudio.google.com](https://aistudio.google.com) | Free 15 req/min |
| **Twilio WhatsApp** | [twilio.com/try-twilio](https://twilio.com/try-twilio) | Free sandbox |

### Step 2 — Configure Backend

```bash
cd hey_memo/backend
cp .env.example .env
# Edit .env with your keys
```

**.env file:**
```
GEMINI_API_KEY=your_key_here
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
TWILIO_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX
PUBLIC_URL=https://your-ngrok-url.ngrok.io  # for voice notes
```

### Step 3 — Start Backend

**Windows:**
```
double-click start.bat
```

**Mac/Linux:**
```bash
chmod +x start.sh && ./start.sh
```

Backend runs at: `http://localhost:8000`
API docs at: `http://localhost:8000/docs`

### Step 4 — Run Flutter App

```bash
cd hey_memo/flutter_app
flutter pub get
flutter run
```

> On a real device, change `baseUrl` in `lib/services/api_service.dart`  
> from `10.0.2.2` to your PC's local IP (e.g. `192.168.1.5`).

### Step 5 — Connect WhatsApp Webhook (Twilio)

1. Install ngrok: `ngrok http 8000`
2. Copy the `https://xxxx.ngrok.io` URL
3. In Twilio Console → WhatsApp Sandbox → set webhook to:  
   `https://xxxx.ngrok.io/whatsapp/webhook`
4. Set `PUBLIC_URL=https://xxxx.ngrok.io` in your `.env`

---

## 💬 How to Use

### Via Flutter App
- Tap **Hey Memo** button → speak or type anything
- Memo confirms back by voice: *"Got it! Added client meeting at 3pm, high priority"*
- Tasks appear on home screen sorted by priority

### Via WhatsApp
| You say | Memo does |
|---------|-----------|
| `remind me at 3pm client meeting` | Adds task, confirms via text + voice note |
| `my passport is in the blue bag` | Stores as memory |
| `list` / `today` | Shows all pending tasks |
| `done` | Marks most recent task as done |
| `snooze` | Snoozes last reminder by 1 hour |

### Priority System
- 🔴 **High** — money, health, boss, deadlines
- 🟡 **Medium** — work tasks, appointments
- 🟢 **Low** — errands, shopping

---

## 🏠 Home Screen Widget (Android)

The widget automatically updates with your top 3 upcoming tasks.
Long-press your home screen → Widgets → search "Hey Memo" → add it.

---

## 🔮 What's Next (V2 Ideas)
- [ ] Wake word "Hey Memo" (Porcupine SDK)
- [ ] iOS WidgetKit support
- [ ] Recurring reminders ("every Monday")
- [ ] Smart suggestions ("Insurance expires in 5 days!")
- [ ] WhatsApp image support (scan bills, save reminders)
