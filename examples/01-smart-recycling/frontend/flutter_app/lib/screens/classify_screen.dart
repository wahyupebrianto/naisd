import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'dart:typed_data';
import '../api.dart' as api;

class ClassifyScreen extends StatefulWidget {
  const ClassifyScreen({super.key});
  @override
  State<ClassifyScreen> createState() => _ClassifyScreenState();
}

class _ClassifyScreenState extends State<ClassifyScreen> {
  XFile? img;
  Uint8List? imgBytes;
  String text = 'Pilih atau ambil foto sampah';
  bool busy = false;

  Future<void> _pick(ImageSource s) async {
    final x = await ImagePicker().pickImage(source: s, maxWidth: 1024);
    if (x == null) return;
    final bytes = await x.readAsBytes();
    setState(() {
      img = x;
      imgBytes = bytes;
      busy = true;
    });
    try {
      final r = await api.predict(img!);
      text = '${r['class']}  (${(r['confidence'] * 100).toStringAsFixed(1)}%)';
    } catch (e) {
      text = '$e';
    }
    setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.all(16),
        child: Column(children: [
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            ElevatedButton(
                onPressed: () => _pick(ImageSource.camera),
                child: const Text('Kamera')),
            const SizedBox(width: 8),
            ElevatedButton(
                onPressed: () => _pick(ImageSource.gallery),
                child: const Text('Galeri')),
          ]),
          const SizedBox(height: 16),
          if (imgBytes != null) Expanded(child: Image.memory(imgBytes!)),
          if (busy) const LinearProgressIndicator(),
          Text(text, style: Theme.of(context).textTheme.headlineSmall),
        ]),
      );
}
