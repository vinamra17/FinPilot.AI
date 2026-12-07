import streamlit as st
import csv
import io
import requests
import pandas as pd
import pipeline as p

st.set_page_config(page_title='FinPilot | Data workspace',page_icon='◈',layout='wide')
st.markdown('''<style>
.block-container {max-width:1200px;padding-top:2.5rem} [data-testid="stMetric"] {border:1px solid #e2e8f0;border-radius:14px;padding:18px;background:#ffffff} [data-testid="stSidebar"] {background:#f1f5f9} h1,h2,h3 {letter-spacing:-.045em} .eyebrow {font-size:12px;letter-spacing:.18em;color:#64748b;font-weight:700} </style>''',unsafe_allow_html=True)
db=p.connect()
def query(sql,args=()):
    return [dict(r) for r in db.execute(sql,args)]
def scalar(sql):
    return db.execute(sql).fetchone()[0] or 0
with st.sidebar:
    st.title('◈ FinPilot')
    st.caption('DATA WORKSPACE / 02')
    page=st.radio('Workspace',['Overview','Pipeline','Privacy','Data sources','Audit'],label_visibility='collapsed')
    st.divider()
    st.caption('LOCAL ENVIRONMENT · SYNTHETIC DATA')
    if st.button('Generate 300 demo events',use_container_width=True):
        p.demo(db); st.rerun()
    st.caption('Single-worker pipeline · SQLite')
st.markdown('<div class="eyebrow">FINPILOT / '+page.upper()+'</div>',unsafe_allow_html=True)
if page=='Overview':
    st.title('Financial intelligence')
    st.caption('A clear view of your processed, consented financial events.')
    income=scalar("SELECT SUM(cents) FROM transactions WHERE kind='income'")/100
    expense=scalar("SELECT SUM(cents) FROM transactions WHERE kind='expense'")/100
    for col,label,value in zip(st.columns(4),['Income','Expenses','Net cash flow','Processed events'],[f'${income:,.2f}',f'${expense:,.2f}',f'${income-expense:,.2f}',scalar('SELECT COUNT(*) FROM transactions')]): col.metric(label,value)
    st.subheader('Monthly cash flow')
    rows=query("SELECT substr(day,1,7) AS month,SUM(CASE WHEN kind='income' THEN cents ELSE 0 END)/100.0 AS income,SUM(CASE WHEN kind='expense' THEN cents ELSE 0 END)/100.0 AS expenses FROM transactions GROUP BY month ORDER BY month")
    if rows:
        st.bar_chart(pd.DataFrame(rows),x='month',y=['income','expenses'])
        st.subheader('Expense composition')
        expenses=query("SELECT category,SUM(cents)/100.0 AS total FROM transactions WHERE kind='expense' GROUP BY category")
        if expenses: st.bar_chart(pd.DataFrame(expenses),x='category',y='total',horizontal=True)
        st.subheader('Forecast & anomalies')
        complete=[r['expenses'] for r in rows if r['month']<p.date.today().strftime('%Y-%m')]
        if len(complete)>=3: st.metric('Next-month baseline (3 completed months)',f'${sum(complete[-3:])/3:,.2f}')
        else: st.info('Three completed months are required for forecasting.')
        st.dataframe(query("SELECT category,COUNT(*) AS events,ROUND(AVG(cents)/100.0,2) AS mean_usd,ROUND(MAX(cents)/100.0,2) AS max_usd FROM transactions WHERE kind='expense' GROUP BY category HAVING COUNT(*)>=5 AND MAX(cents)>3*AVG(cents)"),use_container_width=True)
    else: st.info('Generate demo events, then process them in Pipeline to populate this dashboard.')
elif page=='Pipeline':
    st.title('Pipeline operations'); st.caption('Inspect the queue, process batches and recover failed events.')
    for col,status in zip(st.columns(4),['queued','processed','failed','blocked']): col.metric(status.title(),db.execute('SELECT COUNT(*) FROM events WHERE status=?',(status,)).fetchone()[0])
    size=st.slider('Batch size',10,500,100,10)
    failure=st.checkbox('Simulate a transient failure (three attempts per event)')
    a,b,c=st.columns(3)
    if a.button('Process one batch',type='primary'): p.process(db,size,failure); st.rerun()
    if b.button('Drain queue'):
        while p.process(db,size,failure): pass
        st.rerun()
    if c.button('Replay failed events'): p.replay(db); st.rerun()
    st.subheader('Recent batch performance')
    st.dataframe(query('SELECT id,batch_size,processed AS attempted,ROUND(seconds*1000,2) AS latency_ms,ROUND(processed/MAX(seconds,0.000001),1) AS events_per_second FROM runs WHERE processed>0 ORDER BY id DESC LIMIT 20'),use_container_width=True)
    st.subheader('Event ledger')
    st.dataframe(query('SELECT id,status,attempts,error FROM events ORDER BY created DESC LIMIT 100'),use_container_width=True)
elif page=='Privacy':
    st.title('Consent & privacy'); st.caption('Explicit consent, field allowlisting and aggregate-only sharing.')
    st.info('Revocation deletes processed records and clears financial payloads from the queue. Local database backups are outside this prototype.')
    members=query('SELECT id,consent FROM members ORDER BY id')
    if members:
        token=st.selectbox('Member token',[r['id'] for r in members]); allowed=next(r['consent'] for r in members if r['id']==token)
        st.write('Consent: '+('Granted' if allowed else 'Revoked'))
        if st.button('Revoke consent' if allowed else 'Grant consent'): p.consent(db,token,not allowed); st.rerun()
    st.dataframe(members,use_container_width=True)
    st.subheader('Privacy-filtered export'); st.caption('No member IDs or event IDs. Groups require at least three distinct consenting members. This is not guaranteed anonymity.')
    st.download_button('Download aggregate CSV',p.aggregate_export(db),'aggregate.csv','text/csv')
elif page=='Data sources':
    st.title('Data ingestion'); st.caption('Import structured synthetic financial records or fetch public reference data.')
    st.code('id,member,day,category,cents,kind',language=None)
    st.caption('Use UUID event IDs, an existing consented member token, ISO dates, integer cents and income/expense. Extra columns are discarded.')
    file=st.file_uploader('Upload synthetic CSV',type='csv')
    if file and st.button('Ingest CSV'):
        try: st.json(p.enqueue(db,csv.DictReader(io.StringIO(file.getvalue().decode('utf-8-sig')))))
        except (UnicodeError,csv.Error): st.error('Invalid CSV encoding or format.')
    st.subheader('Public exchange rates'); st.caption('Frankfurter reference rates · no API key required · no member data sent')
    if st.button('Fetch USD reference rates'):
        try:
            r=requests.get('https://api.frankfurter.dev/v1/latest',params={'base':'USD'},timeout=10); r.raise_for_status(); data=r.json(); st.caption('Reference date: '+data['date']); st.dataframe([{'currency':k,'rate':v} for k,v in data['rates'].items()])
        except (requests.RequestException,ValueError,KeyError): st.error('Reference API unavailable. Local pipeline remains operational.')
else:
    st.title('Audit trail'); st.caption('Operational metadata without financial payloads or direct identifiers.')
    st.dataframe(query("SELECT id,action,count,datetime(created,'unixepoch') AS utc FROM audit ORDER BY id DESC LIMIT 200"),use_container_width=True)
db.close()
