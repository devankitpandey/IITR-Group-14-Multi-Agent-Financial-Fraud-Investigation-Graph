from pathlib import Path
import pandas as pd
from fraudshield.graph_intelligence.graph import investigate
from fraudshield.graph_intelligence.focused import focused_evidence, make_focused_figure, export_focused_cases


def sample():
    return pd.DataFrame([
        ('T1','A','B',9800,'2026-01-01 10:00'),
        ('T2','B','C',9500,'2026-01-01 10:04'),
        ('T3','C','D',9200,'2026-01-01 10:08'),
        ('T4','X','Y',100,'2026-01-01 10:30'),
    ], columns=['tx_id','sender','receiver','amount','timestamp'])


def test_focus_keeps_exact_evidence_and_hides_unrelated():
    focus = focused_evidence(investigate(sample(), ['T1'], neighborhood_hops=4), 'T1')
    assert {'T1','T2','T3'}.issubset(set(focus['path_ids']))
    assert 'X' not in focus['nodes']
    assert len(make_focused_figure(focus).data) > 0


def test_export_creates_selectable_html_and_case_json(tmp_path):
    cases = export_focused_cases(sample(), ['T1'], tmp_path)
    assert len(cases) == 1
    assert (tmp_path / 'investigations.html').exists()
    assert (tmp_path / 'case_T1.html').exists()
    assert (tmp_path / 'case_T1.json').exists()
    assert 'T1' in (tmp_path / 'investigations.html').read_text()


def test_reject_unsafe_filename(tmp_path):
    import pytest
    with pytest.raises(ValueError, match='Unsafe'):
        export_focused_cases(sample(), ['../unsafe'], tmp_path)


def test_summary_and_directed_arrows():
    from fraudshield.graph_intelligence.focused import investigation_summary
    focus = focused_evidence(investigate(sample(), ['T1'], neighborhood_hops=4), 'T1')
    summary = investigation_summary(focus)
    assert summary['evidence_transactions'] == 3
    assert summary['evidence_accounts'] == 4
    assert summary['observation_window_minutes'] == 8
    assert summary['observed_transfer_volume'] == 28500
    fig = make_focused_figure(focus)
    assert len(fig.layout.annotations) == 3
    assert all(a.arrowhead == 3 for a in fig.layout.annotations)


def test_case_html_has_direction_summary_and_toggle(tmp_path):
    extended = pd.concat([sample(), pd.DataFrame([('T5','B','Z',50,'2026-01-02 12:00')], columns=sample().columns)], ignore_index=True)
    export_focused_cases(extended, ['T1'], tmp_path)
    page = (tmp_path / 'case_T1.html').read_text(encoding='utf-8')
    assert 'Observed volume' in page
    assert 'Hide context' in page
    assert 'A → B' in page
    assert 'Evidence transactions (chronological)' in page
