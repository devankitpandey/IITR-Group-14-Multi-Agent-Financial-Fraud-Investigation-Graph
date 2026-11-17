"""Owner: Aaryan — Streamlit demonstration."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from fraudshield.pipeline import run
from fraudshield.reporting_ui.storage import save
from fraudshield.reporting_ui.report import pdf_bytes
st.set_page_config(page_title='FraudShield AI',layout='wide')
st.title('🛡️ FraudShield AI')
st.caption('IIT Roorkee Agentic AI Capstone · Synthetic data · Human review required')
n=st.sidebar.slider('Background transactions',500,10000,2000,500)
@st.cache_resource(show_spinner='Running multi-agent investigation...')
def compute(n):return run(n=n)
if st.button('Run investigation',type='primary'):
    st.session_state['result']=compute(n)
if 'result' in st.session_state:
    case,train,test,model=st.session_state['result']
    save(case)
    a,b,c=st.columns(3);a.metric('Flagged transactions',len(case.flagged_ids));b.metric('Risk priority',case.risk.get('priority'));c.metric('Critic approved',str(case.critique.get('approved')))
    tabs=st.tabs(['Transactions','Account graph','Evidence / RAG','Agent review','Report'])
    with tabs[0]:
        st.dataframe(test[test.tx_id.isin(case.flagged_ids)],use_container_width=True)
    with tabs[1]:
        st.write('Linked paths:',case.graph.get('paths',[]));st.write('Cycles:',case.graph.get('cycles',[]))
        edges=case.graph.get('edges',[])
        if edges:
            import networkx as nx
            g=nx.DiGraph([(e['source'],e['target']) for e in edges[:70]])
            pos=nx.spring_layout(g,seed=42)
            fig=go.Figure()
            for u,v in g.edges:
                fig.add_trace(go.Scatter(x=[pos[u][0],pos[v][0]],y=[pos[u][1],pos[v][1]],mode='lines',line=dict(color='#a0aec0',width=1),hoverinfo='skip',showlegend=False))
            fig.add_trace(go.Scatter(x=[pos[u][0] for u in g],y=[pos[u][1] for u in g],text=list(g.nodes),mode='markers+text',textposition='top center',marker=dict(size=10,color='#3b82f6'),showlegend=False))
            fig.update_layout(height=520,xaxis=dict(visible=False),yaxis=dict(visible=False))
            st.plotly_chart(fig,use_container_width=True)
    with tabs[2]:
        for e in case.evidence:st.markdown(f'**{e.source_id} — {e.section}**  \n{e.excerpt}')
    with tabs[3]:st.json({'risk':case.risk,'critic':case.critique,'retries':case.retries,'review_status':case.review_status})
    with tabs[4]:
        st.json(case.report)
        st.download_button('Download PDF report',pdf_bytes(case),file_name='fraudshield_case.pdf',mime='application/pdf')
else:st.info('Click Run investigation to generate and analyze synthetic transactions.')
