import subprocess, sys


def test_finds_deadlines(tmp_path):
    syl = tmp_path / "cs141.txt"
    syl.write_text(
        "CS 141 Program Design II\nSchedule\n"
        "Midterm Exam: October 14, 2026\nProject 1 due September 25, 2026\n"
        "Final Exam: December 9, 2026 at 1pm\nHomework 3 due Oct 2\n"
    )
    out = tmp_path / "out.ics"
    subprocess.run([sys.executable, "sync_syllabuses.py", "--input", str(syl), "--output", str(out)], check=True)
    assert out.read_text().count("BEGIN:VEVENT") >= 3
