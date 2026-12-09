import 'package:flutter_test/flutter_test.dart';
import 'package:mon_cycle/main.dart';

void main() {
  testWidgets('affiche la page de bienvenue', (tester) async {
    await tester.pumpWidget(const MonCycleApp());
    await tester.pumpAndSettle();
    expect(find.text('Commencer'), findsOneWidget);
  });
}
