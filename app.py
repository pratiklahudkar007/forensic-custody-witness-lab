from pathlib import Path
import csv,io,json
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse,StreamingResponse
from typing import Literal
from custody import CASES,check
ROOT=Path(__file__).resolve().parent
app=FastAPI(title='Forensic Custody Witness Lab')
RESULTS={k:check(p) for k,(_,p) in CASES.items()}
@app.get('/')
def home():return FileResponse(ROOT/'index.html')
@app.get('/style.css')
def css():return FileResponse(ROOT/'style.css',media_type='text/css')
@app.get('/ui.js')
def js():return FileResponse(ROOT/'ui.js',media_type='text/javascript')
@app.get('/api/cases')
def cases(decision:Literal['ALL','CONSISTENT','HOLD']='ALL',offset:int=Query(0,ge=0),limit:int=Query(40,ge=1,le=100)):
    rows=[dict(case_id=k,decision=r['decision'],gates=r['gates'],issues=len(r['issues']),events=r['event_count']) for k,r in RESULTS.items() if decision=='ALL' or r['decision']==decision]
    return dict(total=len(rows),rows=rows[offset:offset+limit])
@app.get('/api/cases/{case_id}')
def case(case_id:str):
    if case_id not in CASES:raise HTTPException(404,'Unknown case')
    _,p=CASES[case_id];return {'verification':RESULTS[case_id],'events':p['events'],'checkpoint':p['checkpoint'],'payload':p['payload']}
@app.get('/api/benchmark')
def benchmark():return json.loads((ROOT/'benchmark_results.json').read_text())
@app.get('/api/export')
def export(decision:Literal['ALL','CONSISTENT','HOLD']='ALL'):
    s=io.StringIO();w=csv.writer(s);w.writerow(['case_id','decision','event_count','payload','chain','custody','witness','issue_details'])
    for k,r in RESULTS.items():
        if decision=='ALL' or r['decision']==decision:w.writerow([k,r['decision'],r['event_count'],*r['gates'].values(),' | '.join(i['detail'] for i in r['issues'])])
    return StreamingResponse(iter([s.getvalue()]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=custody-review.csv'})
if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8017)
