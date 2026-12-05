import 'package:flutter/material.dart';

class VisualLoginScreen extends StatefulWidget {
  final Future<String> Function(String, String) login;
  final void Function(String) onAuthenticated;

  const VisualLoginScreen({
    super.key,
    required this.login,
    required this.onAuthenticated,
  });

  @override
  State<VisualLoginScreen> createState() => _VisualLoginScreenState();
}

class _VisualLoginScreenState extends State<VisualLoginScreen> {
  final _username = TextEditingController();
  final _password = TextEditingController();
  bool _loading = false;
  String? _error;

  @override
  void dispose() {
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_loading) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final token = await widget.login(_username.text.trim(), _password.text);
      if (mounted) {
        _password.clear();
        widget.onAuthenticated(token);
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _error =
              'No se pudo iniciar sesión. Revisa tus datos y la conexión.',
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Iniciar sesión')),
    body: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        children: [
          TextField(
            key: const ValueKey('username'),
            controller: _username,
            decoration: const InputDecoration(labelText: 'Usuario'),
          ),
          TextField(
            key: const ValueKey('password'),
            controller: _password,
            obscureText: true,
            decoration: const InputDecoration(labelText: 'Contraseña'),
          ),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: _loading ? null : _submit,
            child: Text(_loading ? 'Ingresando…' : 'Iniciar sesión'),
          ),
        ],
      ),
    ),
  );
}
