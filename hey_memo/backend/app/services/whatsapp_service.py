import os
import tempfile
from gtts import gTTS
from twilio.rest import Client
from app.core.config import get_settings

settings = get_settings()
_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)


def send_whatsapp_text(message: str, to: str = None) -> bool:
    """Send a plain text WhatsApp message via Twilio."""
    recipient = to or settings.twilio_whatsapp_to
    if not recipient:
        return False
    try:
        _client.messages.create(
            from_=settings.twilio_whatsapp_from,
            to=recipient,
            body=message,
        )
        return True
    except Exception as e:
        print(f"[WhatsApp] Text send failed: {e}")
        return False


def send_whatsapp_voice_note(text: str, to: str = None, lang: str = "en") -> bool:
    """
    Generate a voice note from text using gTTS and send it as a WhatsApp
    audio message via Twilio.

    NOTE: Twilio needs a publicly accessible URL for media.
    For local dev, use ngrok to expose your FastAPI server.
    The audio file is served by our /audio/{filename} endpoint.
    """
    recipient = to or settings.twilio_whatsapp_to
    if not recipient:
        return False
    try:
        # Generate MP3
        tts = gTTS(text=text, lang=lang, slow=False)
        audio_dir = "audio_files"
        os.makedirs(audio_dir, exist_ok=True)

        import time
        filename = f"memo_{int(time.time())}.mp3"
        filepath = os.path.join(audio_dir, filename)
        tts.save(filepath)

        # Build public URL (set PUBLIC_URL in .env for production / ngrok in dev)
        public_url = os.getenv("PUBLIC_URL", "http://localhost:8000")
        media_url = f"{public_url}/audio/{filename}"

        _client.messages.create(
            from_=settings.twilio_whatsapp_from,
            to=recipient,
            media_url=[media_url],
        )
        return True
    except Exception as e:
        print(f"[WhatsApp] Voice note send failed: {e}")
        return False


def build_reminder_text(task: dict) -> str:
    """Build a friendly reminder message for a task."""
    title = task.get("title", "your task")
    priority = task.get("priority", "medium")
    emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(priority, "🔔")
    return (
        f"Hey! {emoji} Reminder from Memo:\n\n"
        f"*{title}*\n\n"
        f"Priority: {priority.upper()}\n"
        f"Don't forget! You've got this 💪"
    )


def build_reminder_voice(task: dict) -> str:
    """Build a voice-friendly reminder string (no emoji, clean for TTS)."""
    title = task.get("title", "your task")
    return (
        f"Hey! This is Memo. Reminder: {title}. "
        f"This is a {task.get('priority', 'medium')} priority task. You have got this!"
    )


def build_confirmation_whatsapp(confirmation_text: str, task: dict) -> str:
    """Build a WhatsApp confirmation message after adding a task."""
    priority = task.get("priority", "medium")
    emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(priority, "✅")
    remind_at = task.get("remind_at")
    remind_str = f"\n⏰ Reminder set for: {remind_at}" if remind_at else ""
    return f"{emoji} {confirmation_text}{remind_str}"
