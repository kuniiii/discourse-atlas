"""Alternative D (D-topics-phrases-umap): see d_topics.py and notes.md. Run from the project folder with the harness's run.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d_topics as D  # noqa: E402

NAME = "D-topics-phrases-umap"
SUITES = ('S1', 'S3', 'S4', 'S5')
fit = D.make_fit(NAME, layout='umap', levels=(('region', 14),))
