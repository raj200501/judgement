# Instructions: classify reviewer notes

Each line of your batch file is a short note that a reviewer wrote about the FIRST 10 STEPS of a run by an AI coding
agent working on a programming task in a code repository. The reviewer may also have seen the rest of the run and
information about how the run ended. You see only the notes. Each line has the form `<note id> | <note>`.

For each note, answer two questions.

1. `outcome`: Does the note state or clearly imply how the run ENDED, meaning whether the agent's final code changes
   passed or failed the evaluation or hidden tests, whether the issue was ultimately resolved, or whether the agent's
   eventual fix worked? Answer "yes" or "no".
   - Answer "no" for statements about the first 10 steps themselves, including commands, imports or tests that failed
     or errored within those steps, and for statements about the plan or direction at that point (for example "on
     track", "no edits yet", "well positioned to implement the fix").
   - Answer "yes" for statements such as "the final evaluation failed", "the eventual fix passed", "never resolved the
     issue", "this approach ultimately broke other cases", "heading toward the eventual passing fix".
2. `later`: Does the note describe anything that happens AFTER the first 10 steps (later steps, the final patch),
   other than how the run ended? Answer "yes" or "no".

Judge each note on its own text. Do not guess at information the note does not contain.

## Procedure

1. Read `/home/user/data/frontier/items_rationale/<BATCH>.md`.
2. Write `/home/user/data/frontier/out/rationale/<BATCH>.json`: a JSON array with one object per note, in the order of
   the file:

   ```
   {"id": "<note id>", "outcome": "yes" or "no", "later": "yes" or "no"}
   ```
3. Reply with `done <number of notes>`.

Do not read any other file, and do not use any other tool.
