class Task {
  final int id;
  final String title;
  final String? description;
  final String priority; // high | medium | low
  final String status;   // pending | done | snoozed
  final DateTime? remindAt;
  final String? category;
  final String? location;
  final bool isMemory;
  final DateTime? createdAt;

  const Task({
    required this.id,
    required this.title,
    this.description,
    required this.priority,
    required this.status,
    this.remindAt,
    this.category,
    this.location,
    required this.isMemory,
    this.createdAt,
  });

  factory Task.fromJson(Map<String, dynamic> json) {
    return Task(
      id: json['id'] as int,
      title: json['title'] as String,
      description: json['description'] as String?,
      priority: json['priority'] as String? ?? 'medium',
      status: json['status'] as String? ?? 'pending',
      remindAt: json['remind_at'] != null
          ? DateTime.tryParse(json['remind_at'] as String)
          : null,
      category: json['category'] as String?,
      location: json['location'] as String?,
      isMemory: json['is_memory'] as bool? ?? false,
      createdAt: json['created_at'] != null
          ? DateTime.tryParse(json['created_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'title': title,
        'description': description,
        'priority': priority,
        'status': status,
        'remind_at': remindAt?.toIso8601String(),
        'category': category,
        'location': location,
        'is_memory': isMemory,
        'created_at': createdAt?.toIso8601String(),
      };
}
