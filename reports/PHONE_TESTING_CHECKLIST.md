# Phone testing checklist

Status: **WAITING FOR OWNER DEVICE TEST.** Nothing here has been tested on a real phone.

| Item | Value |
| --- | --- |
| Version | 1.60.1+61 |
| Commit | `efa7d1a53027f83ea1f11627f8a2578c4304cf31` |
| Build run | [52272567577](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52272567577) |
| Download | [gset-test-series-debug-apk](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52272567577/artifacts/18039379672) (126 MB zip, GitHub sign-in needed) |
| APK size | 204,416,172 bytes |
| SHA-256 | `32049b2f78665e788816be1599e815397811920a413244d0d3a5fcc050016d84` |
| Expires | 27 January 2027 |

## Install

1. Open the download link on the phone while signed in to GitHub. Unzip the file.
2. Open the APK and allow installation from this source if Android asks.
3. If it says the app is not installed, remove the older version first. **This erases progress saved on the phone.**

## Check

- [ ] App opens; the Paper-I home screen looks as before
- [ ] Paper-I: open a paper, answer 5 questions, finish, check the score
- [ ] Paper-I mock test shows a real score, not 0
- [ ] Paper-II shows 31 subjects; Computer Science, Philosophy, Indian Culture, Yoga and Statistics are not listed
- [ ] Open each subject once and start one paper
- [ ] Search "physical": two subjects are shown
- [ ] Mathematics December 2002 Q51: "Not scored" and a worked answer marked "not official"
- [ ] Answer a question, go back to it with the number row, press Next: the score does not grow
- [ ] Previous and Next in a mock test keep your answers
- [ ] Gujarati, Sanskrit and Hindi letters look right; Mathematics formulas look right
- [ ] Chemistry August 2017 Q21, Q39, Q43 and Psychology October 2011 Q30 show their figure
- [ ] Jump from a question with a figure to one without: the figure disappears
- [ ] Law in Gujarati mode: English text with a notice
- [ ] Sanskrit August 2017 Q22: shown as not evaluated
- [ ] Close and open the app: bookmarks and mistakes are still there
- [ ] Internet off: subjects and tests still open
- [ ] No long waits or crashes in the large subjects

Phone model: ________  Android version: ________  Date: ________
