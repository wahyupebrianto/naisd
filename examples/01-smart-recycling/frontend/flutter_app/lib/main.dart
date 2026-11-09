import 'package:flutter/material.dart';
import 'screens/chat_screen.dart';
import 'screens/classify_screen.dart';
import 'screens/history_screen.dart';
import 'screens/login_screen.dart';

void main() => runApp(const App());

class App extends StatefulWidget {
  const App({super.key});
  @override
  State<App> createState() => _AppState();
}

class _AppState extends State<App> {
  bool loggedIn = false;
  int tab = 0;

  @override
  Widget build(BuildContext context) {
    final pages = [const ClassifyScreen(), const ChatScreen(), HistoryScreen(key: UniqueKey())];
    return MaterialApp(
      title: 'NANO Recycling',
      theme: ThemeData(colorSchemeSeed: Colors.green),
      home: !loggedIn
          ? LoginScreen(onLogin: () => setState(() => loggedIn = true))
          : Scaffold(
              appBar: AppBar(title: const Text('NANO Recycling')),
              body: pages[tab],
              bottomNavigationBar: NavigationBar(
                selectedIndex: tab,
                onDestinationSelected: (i) => setState(() => tab = i),
                destinations: const [
                  NavigationDestination(icon: Icon(Icons.camera_alt), label: 'Classify'),
                  NavigationDestination(icon: Icon(Icons.chat), label: 'Chat'),
                  NavigationDestination(icon: Icon(Icons.history), label: 'History'),
                ],
              ),
            ),
    );
  }
}
