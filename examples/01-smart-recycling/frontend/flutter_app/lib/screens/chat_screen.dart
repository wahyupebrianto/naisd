import 'package:flutter/material.dart';
import '../api.dart' as api;

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key});
  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final c = TextEditingController();
  final List<String> msgs = [];
  bool busy = false;

  Future<void> _send() async {
    final q = c.text.trim();
    if (q.isEmpty) return;
    c.clear();
    setState(() {
      msgs.add('Anda: $q');
      busy = true;
    });

    try {
      final r = await api.chat(q);
      final srcList = r['sources'] as List? ?? [];

      // Hanya buat teks sumber jika list-nya tidak kosong
      String srcText = '';
      if (srcList.isNotEmpty) {
        final formattedSrc =
            srcList.map((s) => '[${s['id']}] ${s['source']}').join(', ');
        srcText = '\n\nSumber: $formattedSrc';
      }

      setState(() {
        msgs.add('AI: ${r['answer']}$srcText');
      });
    } catch (e) {
      setState(() => msgs.add('Error: $e'));
    }
    setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) => Column(children: [
        Expanded(
          child: ListView(padding: const EdgeInsets.all(12), children: [
            for (final m in msgs)
              Padding(
                  padding: const EdgeInsets.only(bottom: 12), child: Text(m)),
          ]),
        ),
        if (busy) const LinearProgressIndicator(),
        Padding(
          padding: const EdgeInsets.all(8),
          child: Row(children: [
            Expanded(
                child: TextField(
                    controller: c,
                    onSubmitted: (_) => _send(),
                    decoration: const InputDecoration(
                        hintText: 'Tanya soal daur ulang...'))),
            IconButton(onPressed: _send, icon: const Icon(Icons.send)),
          ]),
        ),
      ]);
}
