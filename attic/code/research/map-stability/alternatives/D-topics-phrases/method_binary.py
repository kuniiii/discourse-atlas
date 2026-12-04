"""Alternative D (D-topics-phrases-binary): see d_topics.py and notes.md. Run from the project folder with the harness's run.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d_topics as D  # noqa: E402

NAME = "D-topics-phrases-binary"
SUITES = ('S1', 'S3', 'S4', 'S5')
fit = D.make_fit(NAME, weight='binary')
