"""Tests for the data-embarrassments checks, on small fixtures. Run: .venv/bin/python -m unittest scripts/launch/test_data_checks.py"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_pick_evidence import auc  # noqa: E402
from check_repeats import NOT_A_WORK, kind, near_pairs  # noqa: E402
from check_stranded_after import margin, neighbour_stats  # noqa: E402
from common import norm_title, signal_rank, top_signal  # noqa: E402
from names_sample import pick_proxy  # noqa: E402


def atlas(sg, se, twins=()):
    return {"items": {"sg": sg, "se": se}, "twins": list(twins)}


class NormTitle(unittest.TestCase):
    def test_tags_case_and_accents(self):
        self.assertEqual(norm_title("Gemini 3 Pro Model Card [pdf]"), "gemini 3 pro model card")
        self.assertEqual(norm_title("“Do I Trust the AI?” Towards"), norm_title('"Do I Trust the AI?" Towards'))
        self.assertEqual(norm_title("Café"), "cafe")

    def test_parentheses_but_not_parts(self):
        self.assertEqual(norm_title("Figma product launch keynote (Dylan Field & Yuhki Yamashita)"),
                         norm_title("Figma product launch keynote (Dylan Field, CEO & Co-founder, Figma)"))
        self.assertNotEqual(norm_title("Build the Right Thing (Part 1)"), norm_title("Build the Right Thing (Part 2)"))


class Repeats(unittest.TestCase):
    def test_kind(self):
        r = lambda src, lens, t="x": {"source": src, "lens": lens, "title": t}
        self.assertEqual(kind([r("arXiv", "research"), r("CHI", "research")]), "preprint and its paper, not twinned")
        self.assertEqual(kind([r("HN", "news"), r("HN", "news")]), "HN story posted twice")
        self.assertEqual(kind([r("Config 2025", "talks"), r("Config India 2026", "talks")]), "same talk at two events")
        self.assertEqual(kind([r("World's Fair 2025", "talks"), r("HN", "news")]), "same title in two lenses (a talk and an HN thread)")
        self.assertEqual(kind([r("PACM HCI", "research", "Corrigendum: A"), r("PACM HCI", "research")]), "corrigendum of a paper")

    def test_near_pairs(self):
        t = {1: "openai reaches agreement to buy windsurf for 3b", 2: "openai reaches agreement to buy windsurf for around 3b",
             3: "a completely different title about robots here"}
        self.assertEqual(list(near_pairs(t)), [(1, 2)])

    def test_not_a_work(self):
        for t in ("Corrigendum: Togedule", "Proceedings of The First RiCE Workshop", "Welcome"):
            self.assertTrue(NOT_A_WORK.search(t), t)
        for t in ("Editorial Alignment: A Participatory Approach", "Welcome to the agent era"):
            self.assertFalse(NOT_A_WORK.search(t), t)


class Signal(unittest.TestCase):
    def test_rank_inside_series(self):
        a = atlas([10, 5, None, 100, 1], [0, 0, 0, 1, 1])
        sr = signal_rank(a)
        self.assertNotIn(2, sr)                       # no signal, no rank
        self.assertEqual(sr[0][1:], (1, 2))
        self.assertEqual(sr[3][1:], (1, 2))
        self.assertEqual(top_signal(a, 2), [3, 0])    # same q: the larger raw signal first

    def test_twins_skipped(self):
        self.assertNotIn(1, signal_rank(atlas([3, 4], [0, 0], twins=[[1, 0]])))

    def test_pick_proxy(self):
        lens = {0: 0, 1: 0, 2: 0, 3: 1, 4: 2}
        sr = {0: (0.1,), 1: (0.2,), 2: (0.3,), 3: (0.9,), 4: (0.5,)}
        self.assertEqual(pick_proxy(lens, list(lens), sr, n=4), [0, 4, 3, 1])   # best of each lens first, at most 2 per lens


class Stranded(unittest.TestCase):
    def test_neighbour_stats(self):
        S = np.array([[1, 0], [0.99, 0.14], [0, 1], [0.14, 0.99]], np.float32)
        S /= np.linalg.norm(S, axis=1, keepdims=True)
        X = np.array([[0, 0], [0, 0.01], [1, 1], [1, 1.01]])
        R = np.array([0, 0, 1, 1])
        NN, far, same = neighbour_stats(S, X, R, np.zeros(4, bool), 1)
        self.assertEqual(NN[:, 0].tolist(), [1, 0, 3, 2])
        self.assertTrue((same == 1).all() and (far < 0.02).all())

    def test_margin(self):
        m = margin(np.array([0.15, 0.0, 0.10]), np.array([0.2, 1.0, 0.2]), 0.15, 0.2)
        self.assertAlmostEqual(m[0], 0.0)
        self.assertAlmostEqual(m[1], 2.0)
        self.assertAlmostEqual(m[2], 1 / 3)


class Evidence(unittest.TestCase):
    def test_auc(self):
        self.assertEqual(auc([0.1, 0.2], [0.5, 0.6]), 1.0)
        self.assertEqual(auc([0.5], [0.5]), 0.5)


if __name__ == "__main__":
    unittest.main()
