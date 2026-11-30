from unittest.mock import MagicMock, patch

import pandas as pd

from fraudshield.ui.app import load


@patch("fraudshield.agents.orchestration.get_supervisor")
@patch("fraudshield.ui.app.load_data")
def test_default_load_uses_demo_csv_for_training_and_scoring(load_data, get_supervisor):
    demo = pd.DataFrame({
        "timestamp": ["2022-09-05T00:00:00Z", "2022-09-06T00:00:00Z"],
        "scenario": ["normal", "fan_in"],
        "split": ["dev", "holdout"],
    })
    load_data.return_value = demo
    supervisor = MagicMock()
    supervisor.detector.score.side_effect = lambda frame: frame.assign(score=0.8)
    supervisor.detector.run.return_value = []
    get_supervisor.return_value = supervisor
    load.clear()

    _, loaded, scored, _ = load()

    load_data.assert_called_once_with(data_dir="data/demo")
    pd.testing.assert_frame_equal(supervisor.fit_detector.call_args.args[0], demo.iloc[:1])
    pd.testing.assert_frame_equal(loaded, demo)
    assert scored["suspicious"].tolist() == [True]
    load.clear()
