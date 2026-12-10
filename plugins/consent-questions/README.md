# consent-questions plugin

The claude.ai plugin that holds the consent-questions skill. The skill itself lives in `.claude/skills/consent-questions` (the project skill); `skills/consent-questions` here is a copy, and `tests/plugin.test.js` fails when the two differ.

To release a change:

1. Change the skill in `.claude/skills/consent-questions`.
2. Copy `SKILL.md` and `make_questions.py` into `plugins/consent-questions/skills/consent-questions/`.
3. Raise `version` in `.claude-plugin/plugin.json`.
4. On claude.ai (Customize → Plugins, your upload of consent-questions) upload this folder as the new version, make it current and publish it. The plugin may be installed automatically for the organization's members, so it can only be published from claude.ai.
