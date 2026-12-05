import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../../../core/api_client.dart';
import '../domain/photo_result.dart';

class PhotoApi {
  final ApiClient _client;
  String? _token;
  PhotoApi([ApiClient? client]) : _client = client ?? ApiClient();

  Future<String> login(String username, String password) async {
    if (!kDebugMode && _client.baseUri.scheme != 'https') {
      throw const ApiException('El inicio de sesión requiere HTTPS.');
    }
    final data = await _client.postJson('/api/infraestructura/login/', {
      'username': username,
      'password': password,
    });
    final token = data is Map ? data['token'] : null;
    if (token is! String || token.isEmpty) {
      throw const ApiException('No se pudo interpretar el inicio de sesión.');
    }
    _token = token;
    return token;
  }

  Future<PhotoResult> analyze(Uint8List bytes, Future<void> abort) async {
    if (!kDebugMode && _client.baseUri.scheme != 'https') {
      throw const ApiException('La búsqueda por fotografía requiere HTTPS.');
    }
    final data = await _client.postMultipart(
      '/api/infraestructura/buscar-por-foto/',
      http.MultipartFile.fromBytes('photo', bytes, filename: 'photo'),
      abortTrigger: abort,
    );
    try {
      return PhotoResult.fromJson(data as Map<String, dynamic>);
    } on FormatException {
      throw const ApiException(
        'El análisis devolvió una respuesta que no se pudo interpretar. Inténtalo de nuevo.',
      );
    }
  }

  Future<PhotoResult> analyzeVisual(Uint8List bytes, Future<void> abort) async {
    if (!kDebugMode && _client.baseUri.scheme != 'https') {
      throw const ApiException('El análisis visual requiere HTTPS.');
    }
    final data = await _client.postMultipart(
      '/api/infraestructura/reconocer-modulo/',
      http.MultipartFile.fromBytes('photo', bytes, filename: 'photo'),
      abortTrigger: abort,
      headers: {
        'X-Photo-External-Consent': 'yes',
        if (_token != null) 'Authorization': 'Token $_token',
      },
      timeout: const Duration(seconds: 90),
    );
    try {
      return PhotoResult.fromJson(data as Map<String, dynamic>);
    } on FormatException {
      throw const ApiException('No se pudo interpretar el resultado visual.');
    }
  }
}
