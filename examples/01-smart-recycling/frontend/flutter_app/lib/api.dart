import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';

// Web: localhost | Emulator Android: 10.0.2.2
const baseUrl = 'http://localhost:5000';
String? token;

Map<String, String> get _auth =>
    {if (token != null) 'Authorization': 'Bearer $token'};

Map<String, dynamic> _parse(http.Response r) {
  final body = jsonDecode(r.body) as Map<String, dynamic>;
  if (r.statusCode >= 400)
    throw Exception(body['error'] ?? body['msg'] ?? 'Error ${r.statusCode}');
  return body;
}

Future<Map<String, dynamic>> _post(String path, Map body) async =>
    _parse(await http.post(Uri.parse('$baseUrl$path'),
        headers: {'Content-Type': 'application/json', ..._auth},
        body: jsonEncode(body)));

Future<Map<String, dynamic>> _get(String path) async =>
    _parse(await http.get(Uri.parse('$baseUrl$path'), headers: _auth));

Future<void> register(String u, String p) =>
    _post('/api/register', {'username': u, 'password': p});

Future<void> login(String u, String p) async => token =
    (await _post('/api/login', {'username': u, 'password': p}))['token'];

Future<Map<String, dynamic>> predict(XFile image) async {
  final req = http.MultipartRequest(
      'POST', Uri.parse('$baseUrl/api/predict-image'))
    ..headers.addAll(_auth)
    ..files.add(http.MultipartFile.fromBytes('image', await image.readAsBytes(),
        filename: image.name));
  return _parse(await http.Response.fromStream(await req.send()));
}

Future<Map<String, dynamic>> chat(String q) =>
    _post('/api/chat', {'question': q});
Future<Map<String, dynamic>> history() => _get('/api/history');
Future<Map<String, dynamic>> stats() => _get('/api/stats');
