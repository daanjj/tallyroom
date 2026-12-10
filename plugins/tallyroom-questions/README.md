# tallyroom-questions plugin

The claude.ai plugin that holds the tallyroom-questions skill (formerly consent-questions): it turns questions of any Tallyroom type into a file for "New question set → Create from file". The skill itself lives in `.claude/skills/tallyroom-questions` (the project skill); `skills/tallyroom-questions` here is a copy, and `tests/plugin.test.js` fails when the two differ.

To release a change:

1. Change the skill in `.claude/skills/tallyroom-questions`.
2. Copy `SKILL.md` and `make_questions.py` into `plugins/tallyroom-questions/skills/tallyroom-questions/`.
3. Raise `version` in `.claude-plugin/plugin.json`.
4. On claude.ai (Customize → Plugins, your upload of tallyroom-questions) upload this folder as the new version, make it current and publish it. The plugin may be installed automatically for the organization's members, so it can only be published from claude.ai.

The rename from consent-questions makes this a new plugin on claude.ai: upload it as a new plugin, then retire the consent-questions upload.
