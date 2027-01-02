# Android release guide

App ID `com.dhaval.gsettestseries`, version 1.100.0 (build 102).

No signed APK or AAB exists for this version. The workflow stops if a signing secret is missing.

1. Finish `PHONE_TESTING_CHECKLIST.md`.
2. Approve and merge PR #33.
3. In GitHub, open Settings > Secrets and variables > Actions and add these four. Never send the values in chat.
   - `ANDROID_KEYSTORE_BASE64`
   - `ANDROID_KEY_ALIAS`
   - `ANDROID_KEY_PASSWORD`
   - `ANDROID_STORE_PASSWORD`
4. If the app is already on Play Store, use its existing upload key. A new key will be refused.
5. Run Actions > "Build GSET Android Release". It runs the validators and tests, then builds the signed APK and AAB.
6. Note the SHA-256 of both files, install the signed APK on a phone and test it again.
7. Upload the AAB to an internal test track before the public release.

## Release notes draft, 1.100.0

- 33 Paper-II subjects with 31,084 previous-year questions
- New: Law and Physical Education
- Mock tests now show the right score
- Questions without an official answer are not scored
- Better figures, and a notice when a question has no Gujarati text
