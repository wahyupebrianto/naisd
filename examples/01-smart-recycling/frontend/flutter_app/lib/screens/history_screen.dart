import 'package:flutter/material.dart';
import '../api.dart' as api;

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});
  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  late Future<List<Map<String, dynamic>>> data = Future.wait([api.stats(), api.history()]);

  @override
  Widget build(BuildContext context) => FutureBuilder<List<Map<String, dynamic>>>(
        future: data,
        builder: (context, snap) {
          if (snap.hasError) return Center(child: Text('${snap.error}'));
          if (!snap.hasData) return const Center(child: CircularProgressIndicator());
          final s = snap.data![0], h = snap.data![1];
          return ListView(padding: const EdgeInsets.all(12), children: [
            Text('Total klasifikasi: ${s['total_predictions']}   |   Total chat: ${s['total_chats']}',
                style: Theme.of(context).textTheme.titleMedium),
            for (final c in s['by_class'])
              Text('• ${c['class']}: ${c['count']}x (rata-rata ${(c['avg_confidence'] * 100).toStringAsFixed(1)}%)'),
            const Divider(),
            const Text('Riwayat klasifikasi', style: TextStyle(fontWeight: FontWeight.bold)),
            for (final p in h['predictions'])
              Text('${p['created_at']}  ${p['class_name']}  ${(p['confidence'] * 100).toStringAsFixed(1)}%'),
            const Divider(),
            const Text('Riwayat chat', style: TextStyle(fontWeight: FontWeight.bold)),
            for (final c in h['conversations'])
              Padding(padding: const EdgeInsets.only(top: 8), child: Text('Q: ${c['question']}\nA: ${c['answer']}')),
          ]);
        },
      );
}
