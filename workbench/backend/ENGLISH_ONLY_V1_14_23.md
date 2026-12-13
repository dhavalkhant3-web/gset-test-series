# GSET Workbench 1.14.23 - two-language subjects: English by the automation, Gujarati from the page readings

User: "English mate apdu automation kam karse - aene sikhvadi do English khali le aevu."

* Two-language subjects ("English & Gujarati", e.g. Political Science 11): the automation reads and checks
  ONLY the English text (already since 1.14.22: SECOND_LANGUAGE_FROM_REVIEW = True; Gujarati OCR is never
  exported, Gujarati noise does not make a question fail).
* NEW: the export takes the Gujarati text straight from `reviewed_text/<code>_gu_readings.txt`
  (one line `SESSION|qno|question|A|B|C|D`, exactly as printed on the official page; `#` lines = exceptions).
  The id is built the same way as the app id (GSET-POLI11-JUL2004-Q005), so no extra build step:
  AUTO_GSET.bat alone gives app questions with clean English + Gujarati.
* A question reaches the app only when the English passed all checks (official key) AND a Gujarati reading
  exists. Everything else stays in data/exports/exceptions_ALL.json. Nothing is invented.
* Political Science: 1295 of 1300 Gujarati readings are included (19 papers); 5 are exceptions.
* Tests: tests/test_v11423_readings_auto.py.
