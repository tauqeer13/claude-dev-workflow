# Mobile playbook

Applies to: iOS, Android and cross-platform apps (Swift, Kotlin, Flutter, React Native), their
builds and store releases. Runs on: `dev-workflow:builder`; store submission is the user's step.

Checklist:
1. Build numbers only go up; the version and changelog are set before the build.
2. Pre-submission: permissions each have a purpose string, privacy labels match what the app
   collects, no debug flags or test endpoints in the release build.
3. Roll out in phases and stop the rollout if the crash-free rate drops below the project's bar.
4. A released app cannot be recalled: plan a forward fix, and keep the server compatible with
   the app versions still in use.
5. Handle offline, slow network, backgrounding and low memory without losing user input.
6. Platform conventions for navigation, text size and dark mode; test the smallest supported
   screen.

Done when: the release build passes its tests on the lowest supported OS, the submission
checklist is ticked, and the rollout and forward-fix plan are written down.
