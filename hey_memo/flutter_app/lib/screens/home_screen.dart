import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../models/task_model.dart';
import '../services/task_provider.dart';
import '../widgets/voice_input_sheet.dart';
import '../widgets/task_tile.dart';
import 'search_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<TaskProvider>().loadTodayTasks();
    });
  }

  void _openVoiceInput() {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => const VoiceInputSheet(),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0D0D0D),
      body: SafeArea(
        child: Consumer<TaskProvider>(
          builder: (context, provider, _) {
            return RefreshIndicator(
              onRefresh: provider.loadTodayTasks,
              color: const Color(0xFF6C63FF),
              child: CustomScrollView(
                slivers: [
                  _buildAppBar(context),
                  if (provider.isLoading)
                    const SliverFillRemaining(
                      child: Center(
                        child: CircularProgressIndicator(
                          color: Color(0xFF6C63FF),
                        ),
                      ),
                    )
                  else ...[
                    if (provider.errorMessage != null)
                      SliverToBoxAdapter(
                        child: _buildError(provider.errorMessage!),
                      ),
                    _buildSectionHeader('TODAY'),
                    if (provider.todayTasks.isEmpty)
                      _buildEmptyState('No tasks today 🎉')
                    else
                      _buildTaskList(provider.todayTasks, provider),
                    if (provider.upcomingTasks.isNotEmpty) ...[
                      _buildSectionHeader('COMING UP'),
                      _buildTaskList(provider.upcomingTasks, provider),
                    ],
                    if (provider.memories.isNotEmpty) ...[
                      _buildSectionHeader('THINGS YOU STORED'),
                      _buildMemoryList(provider.memories, provider),
                    ],
                    const SliverToBoxAdapter(child: SizedBox(height: 100)),
                  ],
                ],
              ),
            );
          },
        ),
      ),
      floatingActionButton: _buildFab(),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerFloat,
    );
  }

  Widget _buildAppBar(BuildContext context) {
    final now = DateTime.now();
    final dateStr = DateFormat('EEEE, d MMM').format(now);

    return SliverAppBar(
      backgroundColor: const Color(0xFF0D0D0D),
      floating: true,
      pinned: false,
      title: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: const Color(0xFF6C63FF).withOpacity(0.2),
              borderRadius: BorderRadius.circular(10),
            ),
            child: const Text('🧠', style: TextStyle(fontSize: 20)),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Hey Memo',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Text(
                dateStr,
                style: TextStyle(
                  color: Colors.white.withOpacity(0.5),
                  fontSize: 12,
                ),
              ),
            ],
          ),
        ],
      ),
      actions: [
        IconButton(
          icon: const Icon(Icons.search, color: Colors.white70),
          onPressed: () => Navigator.push(
            context,
            MaterialPageRoute(builder: (_) => const SearchScreen()),
          ),
        ),
      ],
    );
  }

  Widget _buildSectionHeader(String title) {
    return SliverToBoxAdapter(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 20, 16, 8),
        child: Text(
          title,
          style: TextStyle(
            color: Colors.white.withOpacity(0.4),
            fontSize: 11,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.5,
          ),
        ),
      ),
    );
  }

  SliverList _buildTaskList(List<Task> tasks, TaskProvider provider) {
    return SliverList(
      delegate: SliverChildBuilderDelegate(
        (context, index) => TaskTile(
          task: tasks[index],
          onDone: () => provider.markDone(tasks[index].id),
          onDelete: () => provider.deleteTask(tasks[index].id),
        ),
        childCount: tasks.length,
      ),
    );
  }

  SliverList _buildMemoryList(List<Task> memories, TaskProvider provider) {
    return SliverList(
      delegate: SliverChildBuilderDelegate(
        (context, index) {
          final m = memories[index];
          return Dismissible(
            key: Key('mem_${m.id}'),
            onDismissed: (_) => provider.deleteTask(m.id),
            background: Container(color: Colors.red.withOpacity(0.3)),
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFF1A1A2E),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: const Color(0xFF6C63FF).withOpacity(0.2),
                ),
              ),
              child: Row(
                children: [
                  const Text('📦', style: TextStyle(fontSize: 18)),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          m.title,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        if (m.location != null)
                          Text(
                            '📍 ${m.location}',
                            style: TextStyle(
                              color: Colors.white.withOpacity(0.5),
                              fontSize: 12,
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        },
        childCount: memories.length,
      ),
    );
  }

  Widget _buildEmptyState(String msg) {
    return SliverToBoxAdapter(
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Text(
            msg,
            style: TextStyle(color: Colors.white.withOpacity(0.4), fontSize: 14),
          ),
        ),
      ),
    );
  }

  Widget _buildError(String msg) {
    return Container(
      margin: const EdgeInsets.all(16),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.red.withOpacity(0.1),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: Colors.red.withOpacity(0.3)),
      ),
      child: Text(msg, style: const TextStyle(color: Colors.redAccent, fontSize: 13)),
    );
  }

  Widget _buildFab() {
    return GestureDetector(
      onTap: _openVoiceInput,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            colors: [Color(0xFF6C63FF), Color(0xFF9B59B6)],
          ),
          borderRadius: BorderRadius.circular(30),
          boxShadow: [
            BoxShadow(
              color: const Color(0xFF6C63FF).withOpacity(0.4),
              blurRadius: 20,
              offset: const Offset(0, 6),
            ),
          ],
        ),
        child: const Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.mic, color: Colors.white, size: 20),
            SizedBox(width: 8),
            Text(
              'Hey Memo',
              style: TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.bold,
                fontSize: 15,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
