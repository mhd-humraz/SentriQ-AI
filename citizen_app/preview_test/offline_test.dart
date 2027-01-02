import 'package:flutter_test/flutter_test.dart';
import 'package:sentriq_citizen/main.dart';

void main() {
  testWidgets('offline preview shows only a fictional route and clears it',
      (tester) async {
    await tester.pumpWidget(const CitizenApp());
    expect(find.text('Offline preview · Fictional campus'), findsOneWidget);
    expect(find.text('Use device location'), findsNothing);
    await tester.tap(find.text('Show sample drill'));
    await tester.pumpAndSettle();
    expect(find.text('Demo courtyard'), findsOneWidget);
    await tester.pump(const Duration(seconds: 31));
    expect(find.text('Demo courtyard'), findsNothing);
  });
}
