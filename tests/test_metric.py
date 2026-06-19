"""Official metric doctest regression."""

import pandas as pd

from tree_opti.metric import score_submission


def test_official_doctest_example():
    data = [["002_0", "s-0.2", "s-0.3", "s335"], ["002_1", "s0.49", "s0.21", "s155"]]
    submission = pd.DataFrame(columns=["id", "x", "y", "deg"], data=data)
    sc = score_submission(submission, "id")
    assert abs(sc - 0.877038143325) < 1e-6
