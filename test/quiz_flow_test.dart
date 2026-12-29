import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:gset_test_series/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> question(String id, String? answer, {String gu = '', String image = '', String passage = ''}) => {
      'id': id,
      'question_en': 'Stem $id',
      'question_gu': gu,
      'options_en': ['first', 'second', 'third', 'fourth'],
      'options_gu': <String>[],
      'answer': answer,
      'topic': 'T',
      'image_asset': image,
      'passage_en': passage,
      'passage_gu': '',
      'review_flag': false,
    };

Finder rich(String text) =>
    find.byWidgetPredicate((w) => w is RichText && w.text.toPlainText().contains(text));

Future<void> open(WidgetTester tester, List<Map<String, dynamic>> data, {bool gu = false, bool mock = false}) async {
  SharedPreferences.setMockInitialValues({});
  tester.view.physicalSize = const Size(1200, 3200);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MaterialApp(
    home: TestPage(data: data, gu: gu, mock: mock, title: 'Quiz', bookmarks: const {}, mistakes: const {}, onStateChanged: (_, __) async {}),
  ));
  await tester.pump();
}

Future<void> settle(WidgetTester tester) async {
  for (var n = 0; n < 8; n++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

Future<void> close(WidgetTester tester) => tester.pumpWidget(const SizedBox());

Future<void> answer(WidgetTester tester, String option) async {
  await tester.tap(rich(option).first);
  await tester.pump();
  await tester.tap(find.text('Submit Answer'));
  await settle(tester);
}

void main() {
  testWidgets('tip, concept and memory trick are shown with labels in their own language', (tester) async {
    await open(tester, [
      {...question('q1', 'B'), 'tip_en': 'Read the units.', 'concept_en': 'Power is energy per time.', 'trick_en': 'P for per.'},
      {...question('q2', 'B'), 'tip_en': 'એકમ વાંચો.', 'concept_en': 'કાર્ય અને સમય.'},
      {...question('q3', 'B'), 'tip_en': 'Old tip.'},
    ]);
    await answer(tester, 'B. second');
    expect(find.text('💡 Exam Tip: Read the units.\n\n📌 Concept to remember: Power is energy per time.\n\n🧠 Memory trick: P for per.'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await settle(tester);
    await answer(tester, 'B. second');
    expect(find.text('💡 ટિપ: એકમ વાંચો.\n\n📌 યાદ રાખો: કાર્ય અને સમય.'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await settle(tester);
    await answer(tester, 'B. second');
    expect(find.text('💡 Exam Tip: Old tip.'), findsOneWidget);
    await close(tester);
  });

  testWidgets('right, wrong and unscored answers are shown and scored correctly', (tester) async {
    await open(tester, [question('q1', 'B'), question('q2', 'A'), question('q3', 'Z'), question('q4', null)]);

    await answer(tester, 'B. second');
    expect(find.text('✅ Correct'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await settle(tester);

    await answer(tester, 'D. fourth');
    expect(find.text('❌ Wrong'), findsOneWidget);
    expect(find.text('Correct Answer: A'), findsOneWidget);
    await tester.tap(find.text('Next'));
    await settle(tester);

    for (final last in [false, true]) {
      await answer(tester, 'C. third');
      expect(find.text('⚠️ Not evaluated according to the official key.'), findsOneWidget);
      await tester.tap(find.text(last ? 'View Result' : 'Next'));
      await settle(tester);
    }
    // Two of the four questions count.
    expect(find.text('1 / 2'), findsOneWidget);
    expect(find.text('50.0%'), findsOneWidget);
    await close(tester);
  });

  testWidgets('a mock test with an empty answer can be submitted', (tester) async {
    await open(tester, [question('q1', 'A'), question('q2', null)], mock: true);
    await tester.tap(rich('A. first').first);
    await tester.pump();
    await tester.tap(find.text('Next'));
    await settle(tester);
    await tester.tap(rich('B. second').first);
    await tester.pump();
    await tester.tap(find.text('Submit Mock Test'));
    await settle(tester);
    expect(find.text('1 / 1'), findsOneWidget);
    await close(tester);
  });

  testWidgets('a mock test counts right, wrong, skipped and unscored answers', (tester) async {
    await open(tester, [question('q1', 'A'), question('q2', 'B'), question('q3', 'C'), question('q4', 'Z')], mock: true);
    for (final choice in ['A. first', 'A. first', null, 'D. fourth']) {
      if (choice != null) {
        await tester.tap(rich(choice).first);
        await tester.pump();
      }
      final next = find.text('Next');
      await tester.tap(next.evaluate().isNotEmpty ? next : find.text('Submit Mock Test'));
      await settle(tester);
    }
    expect(find.text('1 / 3'), findsOneWidget);
    expect(find.text('Attempted: 3 / 4'), findsOneWidget);
    await close(tester);
  });

  testWidgets('a figure does not stay on screen after jumping to another question', (tester) async {
    await open(tester, [question('q1', 'A', image: 'assets/images/chemical_aug17_q34.png'), question('q2', 'B')]);
    await settle(tester);
    expect(find.byType(Image), findsOneWidget);
    await tester.tap(find.widgetWithText(ChoiceChip, '2'));
    await settle(tester);
    expect(rich('Stem q2'), findsWidgets);
    expect(find.byType(Image), findsNothing);
    await close(tester);
  });

  testWidgets('English is shown with a notice when Gujarati text is missing', (tester) async {
    await open(tester, [question('q1', 'A', passage: 'Shared passage')], gu: true);
    expect(rich('Stem q1'), findsWidgets);
    expect(rich('A. first'), findsWidgets);
    expect(find.text('Shared passage'), findsOneWidget);
    expect(find.textContaining('ગુજરાતી લખાણ app માં નથી'), findsOneWidget);
    await close(tester);
  });

  testWidgets('Gujarati text is shown when it exists', (tester) async {
    await open(tester, [question('q1', 'A', gu: 'ગુજરાતી પ્રશ્ન')], gu: true);
    expect(rich('ગુજરાતી પ્રશ્ન'), findsWidgets);
    expect(find.textContaining('ગુજરાતી લખાણ app માં નથી'), findsNothing);
    await close(tester);
  });

  testWidgets('a worked answer without an official key is shown but never scored', (tester) async {
    final q = question('q1', 'Z')..addAll({'official_key_status': 'not_available', 'unofficial_worked_answer': 'C'});
    await open(tester, [q, question('q2', 'A')]);
    await answer(tester, 'C. third');
    expect(find.text('⚠️ Not scored: no official answer is available for this question.'), findsOneWidget);
    expect(find.text('Worked answer (not official): C'), findsOneWidget);
    expect(find.text('✅ Correct'), findsNothing);
    await tester.tap(find.text('Next'));
    await settle(tester);
    await answer(tester, 'A. first');
    await tester.tap(find.text('View Result'));
    await settle(tester);
    expect(find.text('1 / 1'), findsOneWidget);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getInt('gset_total_attempted'), 1);
    expect(prefs.getInt('gset_total_correct'), 1);
    await close(tester);
  });

  testWidgets('an answered question cannot be scored twice', (tester) async {
    await open(tester, [question('q1', 'A'), question('q2', 'B')]);
    await answer(tester, 'A. first');
    await tester.tap(find.widgetWithText(ChoiceChip, '2'));
    await settle(tester);
    await answer(tester, 'B. second');
    await tester.tap(find.widgetWithText(ChoiceChip, '1'));
    await settle(tester);
    await tester.tap(find.text('Next'));
    await settle(tester);
    expect(find.text('Submit Answer'), findsNothing);
    await tester.tap(find.text('View Result'));
    await settle(tester);
    expect(find.text('2 / 2'), findsOneWidget);
    await close(tester);
  });

  testWidgets('Previous and Next keep mock answers', (tester) async {
    await open(tester, [question('q1', 'A'), question('q2', 'B')], mock: true);
    await tester.tap(rich('A. first').first);
    await tester.pump();
    await tester.tap(find.text('Next'));
    await settle(tester);
    expect(rich('Stem q2'), findsWidgets);
    await tester.tap(find.text('Previous'));
    await settle(tester);
    expect(rich('Stem q1'), findsWidgets);
    await tester.tap(find.text('Next'));
    await settle(tester);
    await tester.tap(find.text('Submit Mock Test'));
    await settle(tester);
    expect(find.text('1 / 2'), findsOneWidget);
    await close(tester);
  });

  testWidgets('wrong answers cost no marks', (tester) async {
    await open(tester, [question('q1', 'A'), question('q2', 'B')], mock: true);
    await tester.tap(rich('A. first').first);
    await tester.pump();
    await tester.tap(find.text('Next'));
    await settle(tester);
    await tester.tap(rich('A. first').first);
    await tester.pump();
    await tester.tap(find.text('Submit Mock Test'));
    await settle(tester);
    expect(find.text('1 / 2'), findsOneWidget);
    expect(find.text('50.0%'), findsOneWidget);
    await close(tester);
  });

  testWidgets('the language button switches the question text', (tester) async {
    await open(tester, [question('q1', 'A', gu: 'ગુજરાતી પ્રશ્ન')]);
    expect(rich('Stem q1'), findsWidgets);
    await tester.tap(find.byIcon(Icons.translate));
    await settle(tester);
    expect(rich('ગુજરાતી પ્રશ્ન'), findsWidgets);
    expect(rich('Stem q1'), findsNothing);
    await close(tester);
  });
}
