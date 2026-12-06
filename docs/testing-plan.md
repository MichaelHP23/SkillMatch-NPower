# Testing Plan

## Strategy

There are three layers:

1. **Unit tests** check one module at a time (taxonomy, scoring, courses, quiz).
   The database tests build a real SQLite file in a temporary folder.
2. **App tests** run `app.py` with Streamlit's `AppTest`, which clicks buttons
   without opening a browser. One is an end-to-end smoke test on the sample data.
3. **CI** (`.github/workflows/tests.yml`) installs `requirements.txt` on Ubuntu
   with Python 3.11 and runs the whole suite on every push and pull request to
   `main`. Any failing test fails the build.

Run the tests locally from the project folder:

```bash
pytest
```

## What each test file covers

| File | Covers |
|---|---|
| `tests/test_taxonomy.py` | Skill name variants, spacing before "+", fuzzy matching for typos, unrelated and short strings staying unmapped |
| `tests/test_scoring.py` | Match score, opportunity with no requirements, ranking order, tied scores keeping input order |
| `tests/test_courses.py` | Course list vs. taxonomy, course ranking, completed courses, unknown course names, timeline order, unteachable skills, shorter course winning a tie, empty list cells |
| `tests/test_db.py` | Taxonomy seeding, loading and matching, determinism, unmapped view, bad CSVs (missing column, duplicate id, blank name), header-only students CSV, safe CSV export |
| `tests/test_quiz.py` | Quiz scoring, blank and missing answers, no questions, exam size and answer indexes |
| `tests/test_app.py` | App runs on sample data and leaves no database behind, exam message at and just below `READY_THRESHOLD`, header-only students CSV shows a warning |

## Known gaps and limitations

- A header-only students CSV used to crash the app with an `IndexError`. It now
  shows a warning, and there is a test for it. The same check covers a
  header-only opportunities CSV, but that case has no test of its own.
- **Threshold logic is still inline in `app.py`.** `READY_THRESHOLD` is defined
  in `src/quiz.py`, but the `score >= READY_THRESHOLD` comparison is in
  `app.py`. It can only be tested by driving the whole app. Moving it into a
  function in `src/quiz.py` would allow a small unit test.
- The threshold test uses a fake 10 question exam, because 70% can't be hit
  exactly on the real 21 question exam.
- The rest of the logic written directly in `app.py` (gap table, timeline chart,
  uploads, downloads, unmapped skills panel) is not checked. File upload is not
  tested at all.
- `src/pipeline.py` (the command line tool) has no tests.
- Ties are only partly defined. The `ranked_matches` view sorts by score with no
  second sort key, so tied rows have no guaranteed order. The tie test covers
  `rank_opportunities_for_student`, which the app does not use. Ties in
  `rank_courses` are not tested.
- Courses with circular prerequisites are not tested.
- All data is mock data. Nothing has been tested with real NPower exports or
  large files.
- No browser, accessibility, or coverage measurement testing.
- CI only runs Python 3.11 on Ubuntu. Dependency versions are not pinned, so a
  new release could break the build without any code change.
- The app uses the deprecated `use_container_width` argument, which prints
  warnings and may stop working in a newer Streamlit.
