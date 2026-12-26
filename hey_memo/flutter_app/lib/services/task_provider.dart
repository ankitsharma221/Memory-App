import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'dart:convert';
import '../models/task_model.dart';
import 'api_service.dart';

class TaskProvider extends ChangeNotifier {
  List<Task> todayTasks = [];
  List<Task> upcomingTasks = [];
  List<Task> memories = [];
  List<Task> searchResults = [];
  bool isLoading = false;
  String? errorMessage;

  // ── Load home screen data ─────────────────────────────────────────────────
  Future<void> loadTodayTasks() async {
    isLoading = true;
    errorMessage = null;
    notifyListeners();
    try {
      final data = await ApiService.getTodayTasks();
      todayTasks = data['today'] ?? [];
      upcomingTasks = data['upcoming'] ?? [];
      memories = data['memories'] ?? [];
      await _cacheForWidget();
    } catch (e) {
      errorMessage = 'Could not connect to Memo. Is the server running?';
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  // ── Add task via natural language ─────────────────────────────────────────
  Future<String?> addTask(String message) async {
    try {
      final result = await ApiService.addTask(message);
      await loadTodayTasks();
      return result['confirmation'] as String?;
    } catch (e) {
      errorMessage = 'Failed to add task.';
      notifyListeners();
      return null;
    }
  }

  // ── Search ────────────────────────────────────────────────────────────────
  Future<void> search(String query) async {
    if (query.trim().isEmpty) {
      searchResults = [];
      notifyListeners();
      return;
    }
    try {
      searchResults = await ApiService.searchTasks(query);
      notifyListeners();
    } catch (_) {
      searchResults = [];
    }
  }

  // ── Mark done ─────────────────────────────────────────────────────────────
  Future<void> markDone(int taskId) async {
    await ApiService.markDone(taskId);
    await loadTodayTasks();
  }

  // ── Delete ────────────────────────────────────────────────────────────────
  Future<void> deleteTask(int taskId) async {
    await ApiService.deleteTask(taskId);
    await loadTodayTasks();
  }

  // ── Cache tasks for home screen widget ───────────────────────────────────
  Future<void> _cacheForWidget() async {
    final prefs = await SharedPreferences.getInstance();
    final widgetData = [
      ...todayTasks.take(3).map((t) => t.toJson()),
      ...upcomingTasks.take(2).map((t) => t.toJson()),
    ];
    await prefs.setString('widget_tasks', jsonEncode(widgetData));
  }
}
