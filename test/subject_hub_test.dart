import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:gset_test_series/main.dart';

Future<void> open(WidgetTester tester) async {
  tester.view.physicalSize = const Size(1200, 9000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.runAsync(() async {
    await tester.pumpWidget(const MaterialApp(home: SubjectHubPage(gu: false)));
    await Future<void>.delayed(const Duration(seconds: 1));
  });
  await tester.pump();
  await tester.pump();
}

void main() {
  testWidgets('subjects without official papers are hidden', (tester) async {
    await open(tester);
    expect(find.text('33 Subjects'), findsOneWidget);
    expect(find.text('Physical Sciences'), findsOneWidget);
    expect(find.text('Law'), findsOneWidget);
    expect(find.text('Computer Science & Applications'), findsOneWidget);
    expect(find.text('Philosophy'), findsOneWidget);
    for (final name in ['Indian Culture', 'Yoga', 'Statistics']) {
      expect(find.text(name), findsNothing);
    }
  });

  testWidgets('subject search filters the list and reports no match', (tester) async {
    await open(tester);
    await tester.enterText(find.byType(TextField), 'physical');
    await tester.pump();
    expect(find.text('Physical Sciences'), findsOneWidget);
    expect(find.text('Physical Education'), findsOneWidget);
    expect(find.text('Law'), findsNothing);
    await tester.enterText(find.byType(TextField), 'zzzz');
    await tester.pump();
    expect(find.text('No subject found.'), findsOneWidget);
  });
}
