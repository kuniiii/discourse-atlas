"""The method interface. A method file defines NAME, optional SUITES, and fit(ctx, seed, fit_ids)."""
import dataclasses
import numpy as np


@dataclasses.dataclass
class Result:
    """What fit() returns per level.

    M       n x k float array, rows sum to 1 (one-hot for a hard method); row order = ctx rows
    labels  optional list of k strings (the runner fills each group's top phrases where None)
    none    optional column index of a "none of these" group
    xy      optional n x 2 positions
    """
    M: np.ndarray
    labels: list = None
    none: int = None
    xy: np.ndarray = None
