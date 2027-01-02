"""The live demo must keep running, and must show what it claims."""
import re
import sys

from scripts import demo_ending


def test_demo_runs_and_the_goal_changes_the_ending(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(demo_ending, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["demo_ending.py"])
    demo_ending.main()
    plain, goal = map(int, re.findall(r"ends on C: (\d+)%", capsys.readouterr().out))
    assert plain < 40 and goal > 80
    assert (tmp_path / "demo_output" / "plain.mid").exists() and (tmp_path / "demo_output" / "goal.mid").exists()
