---
name: tallyroom-questions
description: Create a Tallyroom questions file (JSON) with any mix of question types (scale, multiple choice with optional comments, open, consent (traffic light), dilemma, ranker, voter, weights), ready to import via "New question set → Create from file". Use when the user wants to make, convert or draft questions, a question set, a consent round, a poll, a ranking, a dot vote or a percentage split for Tallyroom.
---

# Tallyroom questions → import file

Turn the user's questions into a JSON file that Tallyroom reads with **New question set → Create from file**. Every question type Tallyroom has is supported. `make_questions.py` (in the same folder as this `SKILL.md`) checks each question the way Tallyroom's editor does, picks the category and writes the file.

## The question types

| kind | What participants do | What you need from the user | Defaults |
|---|---|---|---|
| `scale` | rate on a Likert scale | the statement | 1–5, "Strongly disagree" … "Strongly agree" (`min` 0–10, `max` up to 11, `lo`, `hi`) |
| `options` | pick one of several, optionally with a comment | 2–11 options; whether to ask for a comment | no comment |
| `open` | write a short answer | the question | `maxLen` 500 characters (20–2000) |
| `consent` | consent / concern / objection (green, yellow, red), with a written comment on concern and objection | the proposal | labels Consent / Zorg / Bezwaar |
| `dilemma` | choose one of exactly two, plus a confidence rating | the two options | confidence 1–5 "How confident are you in your choice?", "Not at all" … "Very" (`conf` object) |
| `ranker` | drag items into order of priority | 2–11 items | — |
| `weights` | divide 100% over options (the boxes always add up to 100) | 2–11 options | — |
| `voter` | spread a number of votes over items | 2–11 items | `votes` 3 (1–20); `multi` false = at most one vote per item, then `votes` must be lower than the number of items |

A **consent** question always has the consent workflow: the presenter can edit the proposal and start a re-vote, its light is fixed when moving on, and Finish opens the closing overview with actions and the Markdown export. The follow-up prompts for concern and objection (`followUps` yellow and red) are shared by every consent question in the set; the Dutch defaults stay unless the user wants others. A traffic light *without* that workflow is a multiple choice with three options and a comment (below).

**Comments on a multiple choice** (off unless asked for): `"comment": {"ask": "all" | "some", "options": [2, 3], "required": false, "prompt": "…"}`. `ask` "all" asks after every answer, "some" only after the options listed (by number, 1 = first, or by their exact text). `required` true means the answer only counts once the comment is submitted; false makes it optional. `prompt` is the question above the comment box (default "Why did you choose this?"). Short forms: `"comment": true` (optional, after every answer), `"comment": "required"` (required, after every answer), `"comment": [2, 3]` (optional, after options 2 and 3). Participants always tap Submit to send a comment.

**Category.** A set's category decides which types it may hold: Consent, Dilemma, Ranker, Voter and Weights each allow scale, multiple choice and open plus their own type; Generic allows everything. The script picks the narrowest category that fits (only consent questions beside the basic three → Consent; two special types → Generic). Tallyroom skips questions the category does not allow, so the script refuses a category the questions do not fit.

## Steps

1. **Collect the questions.** Ask the user to paste or describe their questions, in one message that also asks for the set name, an optional header (what the audience sees; defaults to the name) and whether answers are anonymous (`named` "no", the default), named ("yes") or under a random name ("random"). If the user already gave these, don't ask again.

2. **Work out each question's type.** Infer it from the wording and the user's request: "rate / agree" → scale; "which of A, B, C" → options; "why / what / describe" → open; a proposal or decision for consent → consent; "and explain why / with a comment" on a choice → options with a comment; "A or B" with two options → dilemma; "order / prioritise" → ranker; "vote / dot vote / pick your top N" → voter; "divide / split / percentage / weight / budget over" → weights. If the user says what the whole set is (e.g. "a consent round"), use that type for every question unless a line clearly needs another. Ask only where the type is unclear.

3. **Ask for what is missing, all in one message**, per question type, using the table: options for multiple choice, exactly two options for a dilemma, items for a ranker or voter, options for weights, and for a voter the number of votes and whether one item may get more than one, and for a multiple choice with a comment after which answers and whether it is required. Offer the defaults instead of asking about them (scale 1–5 with its labels, open 500 characters, confidence 1–5, comment optional and after every answer); change them only when the user asks. Where a tool for multiple-choice questions to the user is available, it is fine to use it for type or setting choices; free text (items, options) is asked in plain conversation.

4. **Confirm before writing** when you inferred types or filled in options: show a short numbered list, one line per question with its type and settings (e.g. `3. Which supplier? — dilemma: Build / Buy, confidence 1–5`), and the category this gives. Keep the user's wording of questions, options and items verbatim; don't rewrite, translate or reorder them. When everything came from the user explicitly, skip the confirmation.

5. **Write the spec** to a temporary file `spec.json` (in a scratch location, not next to the output):
   ```json
   {
    "name": "Team day", "header": "Team day 12 Dec", "named": "no",
    "questions": [
     {"text": "I know what is expected of me", "kind": "scale"},
     {"text": "We move the stand-up to 9:30", "kind": "consent"},
     {"text": "Where do we go?", "kind": "options", "options": ["Beach", "Forest", "City"]},
     {"text": "Is the plan clear?", "kind": "options", "options": ["Yes", "Partly", "No"], "comment": {"ask": "some", "options": [2, 3], "required": true}},
     {"text": "Build or buy?", "kind": "dilemma", "options": ["Build", "Buy"]},
     {"text": "Order the goals", "kind": "ranker", "options": ["Speed", "Quality", "Cost"]},
     {"text": "Which topics next sprint?", "kind": "voter", "options": ["A", "B", "C", "D"], "votes": 2},
     {"text": "How do we split the budget?", "kind": "weights", "options": ["Product", "Marketing", "Support"]},
     {"text": "Anything else?", "kind": "open"}
    ]
   }
   ```
   Leave out fields that keep their default. Optional set fields: `category` (generic, consent, dilemma, ranker, voter, weights; normally let the script choose), `accent` (hex colour), `mode` ("batch" = answer all questions first, the default; "live" = one question at a time), `followUps` `{"yellow": "…", "red": "…"}`.

   For a quick consent round where the user only pasted lines, a plain text file with one question per line also works: every line becomes a consent question (`--plain` for a three-way multiple choice with a required comment on the second and third answer instead, `--kind scale|open` for another type that needs no options).

6. **Run the script.** Use the real path of this skill's folder for `SKILL_DIR`; the skill works from any location and does not need the Tallyroom repository:
   ```bash
   python3 SKILL_DIR/make_questions.py spec.json YYYYMMDD-tallyroom-questions.json
   ```
   Use today's date as the prefix (add a short slug of the set name when it helps, e.g. `20261210-team-day-tallyroom-questions.json`). Write the output where the user can reach it: the current working directory, or, in a chat without a working directory, the folder for downloadable files, and offer the file for download. Command-line options `--name`, `--header`, `--named`, `--category`, `--accent`, `--mode`, `--yellow`, `--red` override the spec.

   If the script prints "Nothing written", it lists every problem (a dilemma with three options, a voter with as many votes as items, …). Fix what you can from what the user said; ask the user about the rest, then run it again.

7. **Report** the file path, the number of questions per type and the category, and say: New question set → Create from file → pick the file (name, header, category and anonymity are filled in from the file). Mention that every question can still be changed in Tallyroom's question editor, including the comment settings of each multiple choice.
