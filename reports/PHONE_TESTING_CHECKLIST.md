# Phone testing checklist

Status: **WAITING FOR OWNER DEVICE TEST.** Nothing here has been tested on a real phone.

| Item | Value |
| --- | --- |
| Version | 1.87.0+89 |
| Commit | `dc735017bc3c15876915dfded54d93bf127ff20d` |
| Build run | [52784618094](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52784618094) |
| Download | [gset-test-series-debug-apk](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52784618094/artifacts/18255542619) (128 MB zip, GitHub sign-in needed) |
| APK size | 207,771,043 bytes |
| SHA-256 | `d5192d0efd06b6901709ba732acd2e12997b08a3943ef9132aa51d156d8d5759` |
| Expires | 29 January 2027 |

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
