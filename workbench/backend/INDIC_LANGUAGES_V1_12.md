# GSET Workbench V1.12 — Hindi, Gujarati, Sanskrit (and bilingual subjects)

## What is handled automatically
| Case | How |
|---|---|
| Question numbers in Devanagari / Gujarati digits (१. ૧.) or with "प्रश्न / પ્રશ્ન" | read as 1., 2., … (question text unchanged) |
| Option letters (क)(ख)(ग)(घ), (अ)(ब)(स)(द), (ક)(ખ)(ગ)(ઘ), (અ)(બ)(ક)(ડ), (१)…(४) | mapped to A–D; letters inside a question's text are kept as printed |
| Answer keys "१ क", "૧ અ", "1 अ" | mapped to A–D |
| Hindi / Gujarati headings (उत्तर कुंजी, અંતિમ, प्रश्नपत्र, दिसंबर, ડિસેમ્બર, हिन्दी …) | understood by the classifier |
| Syllabus "इकाई-१", "એકમ ૨" | units extracted; Devanagari words used for syllabus matching |
| **Scanned** pages | OCR with the subject's language: Hindi → hin+eng, Sanskrit → san+hin+eng, Gujarati → guj+eng, bilingual → eng+guj |
| **Broken Unicode** (shaped Hindi whose ligatures extract as "Ēȱ", "कʏ") | detected, page re-read by OCR |
| **Legacy fonts** (Kruti Dev, DevLys, Shusha, Terafont, LMG, Gopika, Saral …) | detected by font name or by missing script; page re-read by OCR |
| Verification | Hindi/Sanskrit/Gujarati questions must really contain that script (legacy-font garbage can never be verified); OCR records need two agreeing OCR passes |

## OCR fixes that also help English scans
* Pages are rendered with correct 300-dpi metadata (Tesseract assumed 72 dpi before).
* Page mode: first pass psm 6, cross-check pass psm 4 (the old automatic mode lost lines when it split the
  "(" of every option into its own column). Old cached OCR results are re-read once automatically.

## Install the language data (Windows)
Reinstall Tesseract (UB Mannheim) and tick **Additional language data → Hindi, Sanskrit, Gujarati**, or copy
`hin.traineddata`, `san.traineddata`, `guj.traineddata` into `C:\Program Files\Tesseract-OCR\tessdata\`.
`/api/ocr/status` and the run output warn when one is missing.

## Export
OCR-read records carry `media.text_source = "OCR_CONSENSUS"`. Two OCR passes of the same engine can share a
small slip (e.g. a missing anusvara: कि for किं) — the answer is still from the official key.

## Test results (synthetic papers)
27/27 questions verified across Hindi (good text, broken-ligature, legacy-font), Gujarati and scanned Sanskrit;
all 27 answers correct; 1 OCR slip in text (कि / किं) in the scanned Sanskrit paper.
