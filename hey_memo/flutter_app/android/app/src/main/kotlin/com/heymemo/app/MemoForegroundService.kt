package com.heymemo.app

import ai.picovoice.porcupine.*
import android.app.*
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import android.os.Build
import android.os.IBinder
import android.util.Log
import androidx.core.app.NotificationCompat

/**
 * Always-on foreground service.
 * Runs Porcupine wake-word detection in a background thread.
 * When "Hey Memo" is detected it fires a broadcast that Flutter picks up
 * via the MethodChannel bridge in MainActivity.
 */
class MemoForegroundService : Service() {

    companion object {
        const val TAG = "MemoService"
        const val CHANNEL_ID = "hey_memo_channel"
        const val NOTIF_ID = 1
        const val ACTION_WAKE_WORD = "com.heymemo.WAKE_WORD_DETECTED"
        const val ACTION_START = "START"
        const val ACTION_STOP = "STOP"
    }

    private var porcupineManager: PorcupineManager? = null
    private var isRunning = false

    // ── Lifecycle ────────────────────────────────────────────────────────────

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopSelf()
                return START_NOT_STICKY
            }
            else -> startListening()
        }
        return START_STICKY   // Android restarts service if killed
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        isRunning = false
        porcupineManager?.stop()
        porcupineManager?.delete()
        super.onDestroy()
    }

    // ── Foreground notification ──────────────────────────────────────────────

    private fun buildNotification(): Notification {
        createNotificationChannel()
        val openAppIntent = packageManager
            .getLaunchIntentForPackage(packageName)
            ?.let { PendingIntent.getActivity(this, 0, it, PendingIntent.FLAG_IMMUTABLE) }

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("🧠 Hey Memo is listening")
            .setContentText("Say \"Hey Memo\" anytime to add a task")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setOngoing(true)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .setContentIntent(openAppIntent)
            .build()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "Hey Memo",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Wake word listening service"
                setSound(null, null)
            }
            getSystemService(NotificationManager::class.java)
                .createNotificationChannel(channel)
        }
    }

    // ── Porcupine wake word ──────────────────────────────────────────────────

    private fun startListening() {
        if (isRunning) return
        startForeground(NOTIF_ID, buildNotification())

        val accessKey = applicationContext
            .assets
            .open("porcupine_access_key.txt")
            .bufferedReader()
            .readText()
            .trim()

        try {
            porcupineManager = PorcupineManager.Builder()
                .setAccessKey(accessKey)
                // Built-in keyword closest to "Hey Memo" — swap for custom ppn file
                .setKeyword(Porcupine.BuiltInKeyword.HEY_SIRI)   // Replace with custom model
                .setSensitivity(0.7f)
                .build(applicationContext) { keywordIndex ->
                    Log.d(TAG, "Wake word detected! index=$keywordIndex")
                    onWakeWordDetected()
                }

            porcupineManager?.start()
            isRunning = true
            Log.d(TAG, "Porcupine started — listening for wake word")
        } catch (e: PorcupineException) {
            Log.e(TAG, "Porcupine init failed: ${e.message}")
        }
    }

    private fun onWakeWordDetected() {
        // Broadcast to MainActivity which forwards to Flutter via MethodChannel
        sendBroadcast(Intent(ACTION_WAKE_WORD))
    }
}
