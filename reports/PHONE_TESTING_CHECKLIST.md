# Phone testing checklist

Status: **WAITING FOR OWNER DEVICE TEST.** Nothing here has been tested on a real phone.

| Item | Value |
| --- | --- |
| Version | 1.102.0+104 |
| Commit | `605ae682ec779f40cc0fcd12915f05814b0e1b57` |
| Build run | [53296010595](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/53296010595) |
| Download | [gset-test-series-debug-apk](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/53296010595/artifacts/18464353436) (128 MB zip, GitHub sign-in needed) |
| APK size | 208,627,099 bytes |
| SHA-256 | `86356d2077aabb1f6825d888c315f42643335e06f87029d5fa7bcf88ecc235d2` |
| Expires | 1 February 2027 |

## Install

1. Open the download link on the phone while signed in to GitHub. Unzip the file.
2. Open the APK and allow installation from this source if Android asks.
3. If it says the app is not installed, remove the older version first. **This erases progress saved on the phone.**

## Check

- [ ] App opens; the Paper-I home screen looks as before
- [ ] Paper-I: open a paper, answer 5 questions, finish, check the score
- [ ] Paper-I mock test shows a real score, not 0
- [ ] Paper-II shows 33 subjects; Indian Culture, Yoga and Statistics are not listed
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
