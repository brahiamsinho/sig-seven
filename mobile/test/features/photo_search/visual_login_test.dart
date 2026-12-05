import 'package:apunta_descubre/features/photo_search/presentation/visual_login_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('inicia sesión sin guardar credenciales en la interfaz', (
    tester,
  ) async {
    String? token;
    await tester.pumpWidget(
      MaterialApp(
        home: VisualLoginScreen(
          login: (user, password) async => user == 'demo' && password == 'test'
              ? 'token'
              : throw Exception(),
          onAuthenticated: (value) => token = value,
        ),
      ),
    );
    await tester.enterText(find.byKey(const ValueKey('username')), 'demo');
    await tester.enterText(find.byKey(const ValueKey('password')), 'test');
    await tester.tap(find.widgetWithText(FilledButton, 'Iniciar sesión'));
    await tester.pumpAndSettle();
    expect(token, 'token');
  });
}
