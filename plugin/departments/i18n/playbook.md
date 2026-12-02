# Internationalisation playbook

Applies to: user-facing text, dates, numbers, currencies, plurals, right-to-left layouts and
adding a language. Runs on: `dev-workflow:builder`.

Checklist:
1. No user-facing string in code: every one goes through the project's translation catalogue,
   with context for the translator.
2. Dates, numbers, currencies and plurals use the platform's locale APIs, never string joins.
3. Layouts allow about 40% longer text and work right-to-left where a supported language needs it.
4. A pseudo-locale or a missing-key check runs in CI so untranslated text is caught.
5. Store times in UTC and show them in the user's time zone.

Done when: the new text is in the catalogue, the pseudo-locale or missing-key check passes, and
one screen was checked with long text and, if supported, right-to-left.
