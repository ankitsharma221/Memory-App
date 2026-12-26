import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/task_model.dart';

class ApiService {
  // Change to your PC's local IP when testing on a real device
  static const String baseUrl = 'http://10.0.2.2:8000'; // Android emulator → localhost

  // ── Add task from natural language ───────────────────────────────────────
  static Future<Map<String, dynamic>> addTask(String message) async {
    final response = await http.post(
      Uri.parse('$baseUrl/tasks/add'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'message': message,
        'send_whatsapp_confirmation': true,
      }),
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body) as Map<String, dynamic>;
    }
    throw Exception('Failed to add task: ${response.body}');
  }

  // ── Get today's tasks + upcoming + memories ──────────────────────────────
  static Future<Map<String, List<Task>>> getTodayTasks() async {
    final response = await http.get(Uri.parse('$baseUrl/tasks/today'));
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return {
        'today': (data['today'] as List)
            .map((e) => Task.fromJson(e as Map<String, dynamic>))
            .toList(),
        'upcoming': (data['upcoming'] as List)
            .map((e) => Task.fromJson(e as Map<String, dynamic>))
            .toList(),
        'memories': (data['memories'] as List)
            .map((e) => Task.fromJson(e as Map<String, dynamic>))
            .toList(),
      };
    }
    throw Exception('Failed to load tasks');
  }

  // ── Search tasks ─────────────────────────────────────────────────────────
  static Future<List<Task>> searchTasks(String query) async {
    final response =
        await http.get(Uri.parse('$baseUrl/tasks/search?q=${Uri.encodeComponent(query)}'));
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as List;
      return data.map((e) => Task.fromJson(e as Map<String, dynamic>)).toList();
    }
    throw Exception('Search failed');
  }

  // ── Mark task done ────────────────────────────────────────────────────────
  static Future<void> markDone(int taskId) async {
    await http.patch(
      Uri.parse('$baseUrl/tasks/$taskId'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'status': 'done'}),
    );
  }

  // ── Delete task ───────────────────────────────────────────────────────────
  static Future<void> deleteTask(int taskId) async {
    await http.delete(Uri.parse('$baseUrl/tasks/$taskId'));
  }

  // ── Ask Memo a question ───────────────────────────────────────────────────
  static Future<String> queryMemo(String question) async {
    final response = await http.post(
      Uri.parse('$baseUrl/tasks/query'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'question': question}),
    );
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return data['answer'] as String;
    }
    throw Exception('Query failed');
  }
}
