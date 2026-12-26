import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:home_widget/home_widget.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'screens/home_screen.dart';
import 'services/task_provider.dart';
import 'services/wake_word_service.dart';

final FlutterLocalNotificationsPlugin flutterLocalNotificationsPlugin =
    FlutterLocalNotificationsPlugin();

// Global wake word service — lives for full app lifetime
late final WakeWordService wakeWordService;

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Init local notifications
  const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
  const initSettings = InitializationSettings(android: androidInit);
  await flutterLocalNotificationsPlugin.initialize(initSettings);

  // Register home widget app group
  HomeWidget.setAppGroupId('group.hey_memo');

  runApp(
    ChangeNotifierProvider(
      create: (_) => TaskProvider(),
      child: const HeyMemoApp(),
    ),
  );
}

class HeyMemoApp extends StatefulWidget {
  const HeyMemoApp({super.key});

  @override
  State<HeyMemoApp> createState() => _HeyMemoAppState();
}

class _HeyMemoAppState extends State<HeyMemoApp> {
  // Overlay entry for showing live transcript on screen
  OverlayEntry? _transcriptOverlay;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _initWakeWord());
  }

  Future<void> _initWakeWord() async {
    final provider = context.read<TaskProvider>();

    wakeWordService = WakeWordService(
      onCommandReceived: (text) => provider.addTask(text),
      onTranscriptUpdate: (text) => _showTranscriptOverlay(text),
    );

    await wakeWordService.init();
  }

  void _showTranscriptOverlay(String text) {
    _transcriptOverlay?.remove();
    if (text.isEmpty) return;

    _transcriptOverlay = OverlayEntry(
      builder: (_) => Positioned(
        bottom: 120,
        left: 20,
        right: 20,
        child: Material(
          color: Colors.transparent,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: const Color(0xFF6C63FF).withOpacity(0.92),
              borderRadius: BorderRadius.circular(16),
            ),
            child: Row(
              children: [
                const Icon(Icons.mic, color: Colors.white, size: 16),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    text,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 14,
                      fontStyle: FontStyle.italic,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    Overlay.of(context).insert(_transcriptOverlay!);

    // Auto-remove after 5 seconds
    Future.delayed(const Duration(seconds: 5), () {
      _transcriptOverlay?.remove();
      _transcriptOverlay = null;
    });
  }

  @override
  void dispose() {
    wakeWordService.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Hey Memo',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.dark(
          primary: const Color(0xFF6C63FF),
          secondary: const Color(0xFF9B59B6),
          surface: const Color(0xFF1A1A1A),
        ),
        scaffoldBackgroundColor: const Color(0xFF0D0D0D),
        fontFamily: 'Roboto',
        useMaterial3: true,
      ),
      home: const HomeScreen(),
    );
  }
}
