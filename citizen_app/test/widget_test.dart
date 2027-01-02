// Keep the SDK Material import for compatibility with earlier Flutter releases.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sentriq_citizen/main.dart';

void main() {
  testWidgets('requires consent and clears displayed drills when revoked', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(430, 1050));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    var calls = 0;
    await tester.pumpWidget(
      CitizenApp(
        loader: (lat, lon, language) async {
          calls++;
          expect(lat, 10);
          expect(lon, 76);
          expect(language, 'en');
          return [
            {
              'id': '1',
              'message': 'Demo drill',
              'event': 'Campus',
              'zone': 'Hall',
              'expires': DateTime.now().millisecondsSinceEpoch / 1000 + 60,
            },
          ];
        },
      ),
    );
    final check = find.byWidgetPredicate((w) => w is FilledButton);
    expect(tester.widget<FilledButton>(check).onPressed, isNull);
    await tester.enterText(find.byType(TextField).at(0), '10');
    await tester.enterText(find.byType(TextField).at(1), '76');
    await tester.tap(find.byType(CheckboxListTile));
    await tester.pump();
    await tester.ensureVisible(check);
    await tester.tap(check);
    await tester.pumpAndSettle();
    expect(calls, 1);
    expect(find.text('Demo drill'), findsOneWidget);
    await tester.tap(find.byType(CheckboxListTile));
    await tester.pump();
    expect(find.text('Demo drill'), findsNothing);
    expect(tester.widget<FilledButton>(check).onPressed, isNull);
  });

  for (final code in ['en', 'ml', 'hi']) {
    testWidgets('zone results expire in $code', (tester) async {
      await tester.binding.setSurfaceSize(const Size(390, 1200));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      String? language;
      await tester.pumpWidget(CitizenApp(loader: (lat, lon, lang) async {
        language = lang;
        return [];
      }));
      if (code != 'en') {
        await tester.tap(find.byType(DropdownButton<String>));
        await tester.pumpAndSettle();
        await tester.tap(find.text(code == 'ml' ? 'മലയാളം' : 'हिन्दी').last);
        await tester.pumpAndSettle();
      }
      await tester.enterText(find.byType(TextField).first, '10');
      await tester.enterText(find.byType(TextField).last, '76');
      await tester.tap(find.byType(CheckboxListTile));
      await tester.pump();
      await tester.tap(find.text(copy[code]![7]));
      await tester.pumpAndSettle();
      expect(language, code);
      expect(find.text(copy[code]![8]), findsOneWidget);
      await tester.pump(const Duration(seconds: 31));
      expect(find.text(copy[code]![8]), findsNothing);
    });
  }
}
