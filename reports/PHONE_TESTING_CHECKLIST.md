# Phone testing checklist

Status: **WAITING FOR OWNER DEVICE TEST.** Nothing here has been tested on a real phone.

| Item | Value |
| --- | --- |
| Version | 1.104.0+106 |
| Commit | `a2997093aa9f6db7ead3fe9436c01a1e51a3b89f` |
| Build run | [53298970164](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/53298970164) |
| Download | [gset-test-series-debug-apk](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/53298970164/artifacts/18467070110) (128 MB zip, GitHub sign-in needed) |
| APK size | 208,627,091 bytes |
| SHA-256 | `f3e06c9465aaa204fff3bae67fbd8849e2ec028aa57a0e07091c60e6c6321c93` |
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
