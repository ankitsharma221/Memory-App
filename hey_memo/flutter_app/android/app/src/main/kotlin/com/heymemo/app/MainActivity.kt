package com.heymemo.app

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/**
 * Main activity — bridges native Android ↔ Flutter.
 *
 * MethodChannel "com.heymemo/wake_word":
 *   Native → Flutter  : "onWakeWord"  (wake word detected)
 *   Flutter → Native  : "startService" / "stopService"
 */
class MainActivity : FlutterActivity() {

    companion object {
        const val CHANNEL = "com.heymemo/wake_word"
    }

    private var methodChannel: MethodChannel? = null

    // Receives the broadcast from MemoForegroundService
    private val wakeWordReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if (intent?.action == MemoForegroundService.ACTION_WAKE_WORD) {
                // Tell Flutter: wake word was heard → open mic
                methodChannel?.invokeMethod("onWakeWord", null)
            }
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        methodChannel = MethodChannel(
            flutterEngine.dartExecutor.binaryMessenger,
            CHANNEL
        ).also { channel ->
            channel.setMethodCallHandler { call, result ->
                when (call.method) {
                    "startService" -> {
                        startMemoService()
                        result.success(null)
                    }
                    "stopService" -> {
                        stopMemoService()
                        result.success(null)
                    }
                    else -> result.notImplemented()
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        registerWakeWordReceiver()
        startMemoService()   // Auto-start on app launch
    }

    override fun onDestroy() {
        unregisterReceiver(wakeWordReceiver)
        super.onDestroy()
    }

    private fun registerWakeWordReceiver() {
        val filter = IntentFilter(MemoForegroundService.ACTION_WAKE_WORD)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(wakeWordReceiver, filter, RECEIVER_NOT_EXPORTED)
        } else {
            registerReceiver(wakeWordReceiver, filter)
        }
    }

    private fun startMemoService() {
        val intent = Intent(this, MemoForegroundService::class.java).apply {
            action = MemoForegroundService.ACTION_START
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent)
        } else {
            startService(intent)
        }
    }

    private fun stopMemoService() {
        val intent = Intent(this, MemoForegroundService::class.java).apply {
            action = MemoForegroundService.ACTION_STOP
        }
        startService(intent)
    }
}
