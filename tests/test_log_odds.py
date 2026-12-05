"""Phrase log-odds: atlas-v3/build.py (log_odds_z and distinct, the cell labels) and logodds.log_odds (build_map.py)."""
import importlib.util, math, pathlib

import numpy as np
import pytest

from logodds import log_odds

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("atlas_build", ROOT / "atlas-v3" / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def z(yi, yj, prior):
    return B.log_odds_z(np.asarray(yi, float), np.asarray(yj, float), np.asarray(prior, float))


def test_equal_rates_give_zero():
    assert z([10, 4], [10, 4], [1.4, 1.4]) == pytest.approx([0, 0], abs=1e-12)


def test_antisymmetric():
    yi, yj, pr = [30, 5, 2], [10, 20, 2], [4, 2.5, 0.4]
    assert z(yi, yj, pr) == pytest.approx(-z(yj, yi, pr))


def test_more_inside_means_positive():
    assert z([20, 1], [5, 30], [2.5, 3.1])[0] > 0


def test_nan_never_passes_z_min():
    # a phrase with no counts and no prior gives 0/0
    zz = z([0, 5], [0, 1], [0, 0.6])
    assert math.isnan(zz[0])
    assert not (zz[0] >= B.Z_MIN)
    out = B.distinct(np.array([0, 9]), np.array([0, 10]), ["empty", "kept"], 3, min_in=0)
    assert [t for t, _, _ in out] == [1] or out == []


BG_KEYS, BG_YI, BG_DF = ["x", "y", "z"], [1, 1, 1], [200, 200, 200]   # common phrases the cell lacks: the background


def test_distinct_order_stem_skip_and_cap():
    keys = ["voice agent", "voice agents", "robot", "haptic glove", "eeg"] + BG_KEYS
    df = np.array([100, 100, 100, 100, 100] + BG_DF)
    yi = np.array([60, 55, 40, 30, 20] + BG_YI)
    out = B.distinct(yi, df, keys, 3, min_in=3)
    assert [keys[t] for t, _, _ in out] == ["voice agent", "robot", "haptic glove"]   # "voice agents": same stems, skipped
    zs = [s for _, _, s in out]
    assert zs == sorted(zs, reverse=True) and min(zs) >= B.Z_MIN
    assert len(B.distinct(yi, df, keys, 2, min_in=3)) == 2


def test_min_in_floor():
    keys = ["rare", "common"] + BG_KEYS
    out = B.distinct(np.array([2, 50] + BG_YI), np.array([2, 100] + BG_DF), keys, 5, min_in=3)
    assert [keys[t] for t, _, _ in out] == ["common"]


def test_flat_prior_log_odds():
    assert abs(log_odds(10, 100, 100, 1000)) < 0.2                  # equal rates: about 0 (the prior shifts it a little)
    assert log_odds(50, 100, 100, 1000) > 0 > log_odds(1, 100, 300, 1000)
    assert log_odds(30, 100, 50, 1000) == pytest.approx(-log_odds(50, 1000, 30, 100))
