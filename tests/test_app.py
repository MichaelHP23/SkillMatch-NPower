import pandas as pd
from streamlit.testing.v1 import AppTest

from src.db import DEFAULT_DB_PATH
from src.quiz import READY_THRESHOLD


def _db_state():
    return DEFAULT_DB_PATH.stat().st_mtime_ns if DEFAULT_DB_PATH.exists() else None


def test_app_runs_on_sample_data_and_leaves_no_database_behind():
    before = _db_state()
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    at.sidebar.button[0].click().run()

    assert not at.exception
    assert not at.error
    assert at.session_state.ranked_df is not None
    # The app must not write student records into db/ (NFR-7): its
    # database lives in a temporary folder that is deleted after the run.
    assert _db_state() == before


def test_exam_message_right_at_the_ready_threshold(monkeypatch):
    # the real exam has 21 questions so you cant get exactly 70% on it.
    # swap in a fake 10 question exam instead
    fake_exam = []
    for i in range(10):
        fake_exam.append({"question": "Q" + str(i), "choices": ["right", "wrong"], "correct_choice_index": 0})
    monkeypatch.setattr("src.quiz.EXAM", fake_exam)
    assert READY_THRESHOLD == 0.7  # the numbers below assume this

    at = AppTest.from_file("../app.py", default_timeout=60).run()
    at.sidebar.button[0].click().run()

    # 7 right out of 10 = exactly 0.7, should count as ready
    for i in range(10):
        if i < 7:
            at.radio(key="q_S001_" + str(i)).set_value("right")
        else:
            at.radio(key="q_S001_" + str(i)).set_value("wrong")
    submit = [b for b in at.button if b.label == "Submit answers"][0]
    submit.click().run()
    assert not at.exception
    messages = [m.value for m in at.success]
    assert "Looks like a good fit for NPower's technical courses." in messages
    assert len(at.warning) == 0 or "review the basics" not in " ".join(w.value for w in at.warning)

    # now change one to wrong, 6 out of 10 is under the line
    at.radio(key="q_S001_6").set_value("wrong")
    submit = [b for b in at.button if b.label == "Submit answers"][0]
    submit.click().run()
    assert not at.exception
    warnings = " ".join(w.value for w in at.warning)
    assert "review the basics" in warnings
    messages = [m.value for m in at.success]
    assert "Looks like a good fit for NPower's technical courses." not in messages


def test_app_does_not_crash_when_students_csv_is_only_a_header(tmp_path, monkeypatch):
    # AppTest cant upload files, so point the sample students file somewhere else
    empty = tmp_path / "students.csv"
    empty.write_text("student_id,name,skills\n")
    real_read_csv = pd.read_csv

    def fake_read_csv(path, *args, **kwargs):
        if str(path).endswith("sample_students.csv"):
            path = empty
        return real_read_csv(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_csv", fake_read_csv)

    at = AppTest.from_file("../app.py", default_timeout=60).run()
    at.sidebar.button[0].click().run()

    assert not at.exception
    assert "Nothing to match" in at.warning[0].value
