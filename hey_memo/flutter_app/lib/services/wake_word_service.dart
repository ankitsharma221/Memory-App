import 'dart:async';
import 'package:flutter/services.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';

/// Bridges Flutter with the native Android MemoForegroundService.
/// Listens for "onWakeWord" events from Kotlin and triggers
/// the full voice flow: listen → send to backend → speak reply.
class WakeWordService {
  static const _channel = MethodChannel('com.heymemo/wake_word');

  final FlutterTts _tts = FlutterTts();
  final SpeechToText _speech = SpeechToText();

  /// Called when voice input is captured and ready to submit
  final Future<String?> Function(String text) onCommandReceived;

  /// Called to show/update transcription in the UI
  final void Function(String text) onTranscriptUpdate;

  bool _speechReady = false;

  WakeWordService({
    required this.onCommandReceived,
    required this.onTranscriptUpdate,
  });

  Future<void> init() async {
    // Configure TTS — Memo's voice
    await _tts.setLanguage('en-US');
    await _tts.setSpeechRate(0.42);
    await _tts.setPitch(1.05);
    await _tts.setVolume(1.0);

    _speechReady = await _speech.initialize();

    // Listen for wake word events from native Kotlin service
    _channel.setMethodCallHandler((call) async {
      if (call.method == 'onWakeWord') {
        await _onWakeWordDetected();
      }
    });

    // Start the native foreground service
    await _channel.invokeMethod('startService');
  }

  Future<void> dispose() async {
    await _channel.invokeMethod('stopService');
    await _tts.stop();
    await _speech.stop();
  }

  // ── Wake word flow ────────────────────────────────────────────────────────

  Future<void> _onWakeWordDetected() async {
    if (!_speechReady) return;

    // Memo announces itself
    await _speak("Yes? I'm listening.");

    // Small pause after TTS so mic doesn't pick up Memo's own voice
    await Future.delayed(const Duration(milliseconds: 600));

    String transcript = '';

    await _speech.listen(
      onResult: (result) {
        transcript = result.recognizedWords;
        onTranscriptUpdate(transcript);
      },
      listenFor: const Duration(seconds: 20),
      pauseFor: const Duration(seconds: 3),
      partialResults: true,
    );

    // Wait until speech recognition stops
    await Future.doWhile(() async {
      await Future.delayed(const Duration(milliseconds: 300));
      return _speech.isListening;
    });

    if (transcript.trim().isEmpty) {
      await _speak("I didn't catch that. Try again.");
      return;
    }

    // Send to backend → get Memo's reply
    final reply = await onCommandReceived(transcript);
    final replyText = reply ?? "Got it!";

    // Memo speaks the confirmation back
    await _speak(replyText);
  }

  Future<void> _speak(String text) async {
    await _tts.speak(text);
    // Wait for TTS to finish before returning
    final completer = Completer<void>();
    _tts.setCompletionHandler(() => completer.complete());
    await completer.future.timeout(
      const Duration(seconds: 10),
      onTimeout: () {},
    );
  }

  /// Manually trigger the voice flow (from mic button in UI)
  Future<void> triggerManually() async {
    await _onWakeWordDetected();
  }
}
