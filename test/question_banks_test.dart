import 'dart:convert';

import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_test/flutter_test.dart';
import 'package:gset_test_series/main.dart';

/// Loads every registered bank through the app's own loader.
void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Future<List<Map<String, dynamic>>> registry() async {
    final raw = jsonDecode(await rootBundle.loadString('assets/subjects/subjects.json')) as Map;
    return (raw['subjects'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  test('every registered bank loads with the registered number of unique questions', () async {
    final all = <String>{};
    var banks = 0;
    for (final subject in await registry()) {
      final id = subject['id'] as String;
      final expected = subject['questions_loaded'] as int;
      final questions = await PaperIIDataService.loadQuestions(id);
      expect(questions.length, expected, reason: '$id question count');
      if (expected == 0) continue;
      banks++;
      final ids = questions.map((q) => q['id'].toString()).toSet();
      expect(ids.length, questions.length, reason: '$id has rows loaded twice');
      expect(ids.intersection(all), isEmpty, reason: '$id shares IDs with another subject');
      all.addAll(ids);

      final papers = await PaperIIDataService.loadPapers(id);
      final paperIds = papers.map((p) => p['paper_id'].toString()).toSet();
      for (final q in questions) {
        expect(paperIds, contains((q['paper_id'] ?? q['paperId']).toString()), reason: '${q['id']} has no paper');
      }
    }
    expect(banks, 31);
    expect(all.length, 29086);
  });

  test('Paper-III never appears in Paper-II', () async {
    for (final subject in await registry()) {
      final id = subject['id'] as String;
      final paper2 = (await PaperIIDataService.loadQuestions(id)).map((q) => q['id']).toSet();
      final paper3 = (await PaperIIDataService.loadPaperIIIQuestions(id)).map((q) => q['id']).toSet();
      expect(paper2.intersection(paper3), isEmpty, reason: id);
      expect(paper2.where((q) => q.toString().contains('_p3_')), isEmpty, reason: id);
    }
    expect((await PaperIIDataService.loadPaperIIIQuestions('physical_sciences')).length, 75);
  });

  test('a subject without a bank is empty instead of failing', () async {
    for (final id in ['computer_science_applications', 'philosophy', 'yoga', 'no_such_subject']) {
      expect(await PaperIIDataService.loadQuestions(id), isEmpty);
      expect(await PaperIIDataService.loadPapers(id), isEmpty);
      expect(await PaperIIDataService.loadPaperIIIQuestions(id), isEmpty);
    }
  });

  test('Gujarati and Sanskrit text keeps its script', () async {
    final gujarati = await PaperIIDataService.loadQuestions('gujarati');
    final sanskrit = await PaperIIDataService.loadQuestions('sanskrit');
    bool has(Map<String, dynamic> q, RegExp script) =>
        script.hasMatch('${q['question_gu']}${q['question_en']}${q['options_gu']}');
    expect(gujarati.where((q) => !has(q, RegExp(r'[\u0A80-\u0AFF]'))).map((q) => q['id']), isEmpty);
    expect(sanskrit.where((q) => has(q, RegExp(r'[\u0900-\u097F]'))).length, greaterThan(800));
    expect(jsonEncode(gujarati).contains('\uFFFD'), isFalse);
    expect(jsonEncode(sanskrit).contains('\uFFFD'), isFalse);
  });

  test('Paper-I keeps its 20 papers and 1,070 questions', () async {
    final rows = (jsonDecode(await rootBundle.loadString('assets/questions.json')) as List).cast<Map>();
    expect(rows.length, 1070);
    expect(papers.length, 20);
    for (final paper in papers) {
      expect(rows.where((q) => q['paperId'] == paper.id).length, paper.questions, reason: paper.id);
    }
  });
}
