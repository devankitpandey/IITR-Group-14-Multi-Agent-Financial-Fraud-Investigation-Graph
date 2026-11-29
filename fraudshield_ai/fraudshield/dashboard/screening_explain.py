"""Display-only interpretation of screening decisions and score histograms."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go

def build_ml_explanations(result: dict) -> tuple[pd.DataFrame, dict]:
    """Human-readable, source-grounded screening interpretation.

    These are rule/decision annotations, NOT per-feature Isolation Forest attributions.
    Do not expose reference labels as if they participated in the prediction.
    """
    scored = result['scored'].copy()
    model_based = bool(result['graph_ready'])
    reviewed_ids = {str(s.tx_id) for s in result.get('signals', [])}
    scored['screening_result'] = np.where(scored['flagged'].astype(bool),
                                          'ML anomaly flagged', 'Not flagged by ML')
    if model_based:
        def explain(row):
            reasons = row.get('reasons', [])
            if not isinstance(reasons, (list, tuple, set)):
                reasons = []
            notes = []
            if 'model_anomaly' in reasons:
                notes.append('Positive Isolation Forest anomaly score')
            if 'high_amount' in reasons:
                notes.append('High-amount rule (amount >= 8,000)')
            if not notes:
                return 'Score did not meet a positive anomaly or high-amount criterion'
            return '; '.join(notes)
        scored['screening_reason'] = scored.apply(explain, axis=1)
        scored['behavioral_corroboration'] = scored.tx_id.astype(str).map(
            lambda x: 'Behavioral candidate in analyzed window' if x in reviewed_ids else
            'Not established (or outside network-analysis window)')
        threshold = {'score_col':'detection_score', 'threshold':0.65,
                     'score_label':'Detection score', 'threshold_label':'Screening cutoff = 0.65',
                     'policy':'Saved synthetic-trained model: detection_score >= 0.65. This is an anomaly-screening cutoff, not a fraud probability.',
                     'formula':'Detection score = clip(0.5 + 2 × anomaly score + 0.35 × high-amount indicator, 0, 1).'}
    else:
        scored['screening_reason'] = np.where(scored['flagged'].astype(bool),
            'Isolation Forest decision: unusual relative to this uploaded sample',
            'Isolation Forest decision: not flagged relative to this uploaded sample')
        scored['behavioral_corroboration'] = 'Unavailable: no verified sender-to-receiver network'
        threshold = {'score_col':'anomaly_score', 'threshold':0.0,
                     'score_label':'Isolation Forest anomaly score (−decision_function)',
                     'threshold_label':'Anomaly decision boundary = 0',
                     'policy':'Upload-fitted Isolation Forest: anomaly_score > 0 indicates an outlier when fitted. There is NO 0.65 decision cutoff in this mode.',
                     'formula':'Detection score is displayed for comparison only; flagged decisions are from Isolation Forest predict().'}
    scored['investigation_status'] = 'Awaiting human verification'
    return scored, threshold


def build_score_histogram(scored: pd.DataFrame, cfg: dict) -> go.Figure:
    """Count-based histogram with correct mode-specific cutoff and coloured bars."""
    vals = pd.to_numeric(scored[cfg['score_col']], errors='coerce').dropna().to_numpy(dtype=float)
    limit = float(cfg['threshold'])
    if not len(vals):
        raise ValueError('No numeric screening scores available for plotting.')
    bins = np.histogram_bin_edges(vals, bins=35)
    # Include the exact decision boundary so coloured bars do not straddle the cutoff.
    if bins[0] < limit < bins[-1]:
        bins = np.unique(np.sort(np.append(bins, limit)))
    counts, edges = np.histogram(vals, bins=bins)
    centres = (edges[1:] + edges[:-1]) / 2
    widths = edges[1:] - edges[:-1]
    colors = ['#d58b7a' if (left >= limit if cfg['score_col'] == 'detection_score' else left > limit) else '#a6bca8' for left in edges[:-1]]
    fig = go.Figure(go.Bar(x=centres, y=counts, width=widths, marker_color=colors,
                           hovertemplate='Score: %{x:.4f}<br>Transactions: %{y:,}<extra></extra>'))
    fig.add_vline(x=limit, line_dash='dash', line_color='#f4cd85', line_width=2,
                  annotation_text=cfg['threshold_label'], annotation_position='top right',
                  annotation_font_color='#f4cd85')
    fig.update_layout(title='Screening score distribution', xaxis_title=cfg['score_label'],
                      yaxis_title='Transaction count', showlegend=False, bargap=0.04,
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#eadfd8'), height=420, margin=dict(l=12,r=12,t=68,b=18))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor='rgba(220,210,205,0.16)')
    return fig
