import pytest

from fraudshield.evaluation.runner import binary_metrics


def test_binary_metrics_confusion_matrix_orientation():
    result = binary_metrics([0, 0, 1, 1], [0, 1, 0, 1])

    assert result["confusion_matrix"] == {
        "labels": ["normal", "suspicious"],
        "rows": "actual",
        "columns": "predicted",
        "values": [[1, 1], [1, 1]],
    }
    assert (result["tn"], result["fp"], result["fn"], result["tp"]) == (1, 1, 1, 1)


def test_binary_metrics_rejects_mismatched_labels():
    with pytest.raises(ValueError, match="same shape"):
        binary_metrics([0, 1], [1])


def test_binary_metrics_rejects_non_binary_labels():
    with pytest.raises(ValueError, match="binary labels"):
        binary_metrics([0, 2], [0, 1])
