import 'package:flutter/material.dart';
import '../api.dart' as api;

class LoginScreen extends StatefulWidget {
  final VoidCallback onLogin;
  const LoginScreen({super.key, required this.onLogin});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final u = TextEditingController(), p = TextEditingController();
  String msg = '';

  Future<void> _go(bool register) async {
    try {
      if (register) await api.register(u.text.trim(), p.text);
      await api.login(u.text.trim(), p.text);
      widget.onLogin();
    } catch (e) {
      setState(() => msg = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Login')),
        body: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(children: [
            TextField(controller: u, decoration: const InputDecoration(labelText: 'Username')),
            TextField(controller: p, obscureText: true, decoration: const InputDecoration(labelText: 'Password')),
            const SizedBox(height: 16),
            Row(children: [
              ElevatedButton(onPressed: () => _go(false), child: const Text('Login')),
              const SizedBox(width: 8),
              OutlinedButton(onPressed: () => _go(true), child: const Text('Register + Login')),
            ]),
            Text(msg, style: const TextStyle(color: Colors.red)),
          ]),
        ),
      );
}
