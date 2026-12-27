"""Independent synthetic evidence-custody verification lab. No real evidence."""
import json,hashlib,copy,random
from datetime import datetime,timedelta,timezone
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(data):return hashlib.sha256(data).hexdigest()
GENESIS='0'*64
# Publicly reproducible fictional witness; this is NOT a production credential.
def fixture_signer():return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(b'fictional custody witness seed only').digest())
TRUSTED_PUBLIC=fixture_signer().public_key()
BASE=datetime(2026,1,1,tzinfo=timezone.utc)
def seal(case,index,prior,head):
    body=dict(case_id=case,event_count=index,head=head,payload_sha256=prior)
    return dict(body=body,signature=fixture_signer().sign(canonical(body)).hex())
def rechain(events):
    prev=GENESIS
    for i,event in enumerate(events):
        event['sequence']=i+1;event['previous']=prev
        event['digest']=sha(canonical({k:v for k,v in event.items() if k!='digest'}));prev=event['digest']
def package(i):
    case=f'E-{i:04d}';payload=f'Fictional ledger excerpt {i:04d}; amount units={100+i*13}; synthetic.'
    digest=sha(payload.encode())
    events=[]
    actors=[('Collect','Unassigned','Examiner-A'),('Transfer','Examiner-A','Vault-B'),('Examine','Vault-B','Vault-B'),('Transfer','Vault-B','Archive-C')]
    for j,(action,frm,to) in enumerate(actors):
        events.append(dict(case_id=case,sequence=j+1,action=action,from_actor=frm,to_actor=to,
            timestamp=(BASE+timedelta(hours=i,minutes=5*j)).isoformat(),payload_sha256=digest))
    rechain(events)
    checkpoint=seal(case,len(events),digest,events[-1]['digest'])
    return dict(case_id=case,payload=payload,events=events,checkpoint=checkpoint)

def check(pkg):
    """Return independent decision gates, with no mutation of evidence.
    Known fixture witness public key is independent of the supplied package.
    """
    case=pkg['case_id']; events=pkg['events']; actual=sha(pkg['payload'].encode())
    issues=[]
    def issue(gate,msg):issues.append(dict(gate=gate,detail=msg))
    # Gates: integrity, continuity, external witness; fail closed on missing witness.
    previous=GENESIS;holder='Unassigned';last_time=None
    for j,event in enumerate(events):
        if event['payload_sha256']!=actual:issue('payload',f'Event {j+1} records a different payload hash')
        if event['sequence']!=j+1 or event['previous']!=previous:issue('chain',f'Event {j+1} has inconsistent sequence or previous digest')
        expected=sha(canonical({k:v for k,v in event.items() if k!='digest'}))
        if expected!=event['digest']:issue('chain',f'Event {j+1} digest mismatch')
        if event['case_id']!=case:issue('custody',f'Event {j+1} belongs to another case')
        ts=datetime.fromisoformat(event['timestamp'])
        if last_time and ts<last_time:issue('custody',f'Event {j+1} recorded before its predecessor')
        if j==0:
            if event['action']!='Collect' or event['from_actor']!='Unassigned' or event['to_actor']=='Unassigned':issue('custody','First event is not a valid collection')
        else:
            if event['from_actor']!=holder or event['to_actor']=='Unassigned':issue('custody',f'Event {j+1} has an invalid custodian')
            if event['action']=='Examine' and event['from_actor']!=event['to_actor']:issue('custody',f'Event {j+1} examination changes custody')
            if event['action']=='Transfer' and event['from_actor']==event['to_actor']:issue('custody',f'Event {j+1} transfer has identical custodians')
            if event['action'] not in ('Examine','Transfer'):issue('custody',f'Event {j+1} unsupported action')
        holder=event['to_actor'];previous=event['digest'];last_time=ts
    if not events:issue('custody','No custody events')
    checkpoint=pkg.get('checkpoint')
    if not checkpoint:issue('witness','No independent checkpoint available')
    else:
        body=checkpoint['body']
        try:TRUSTED_PUBLIC.verify(bytes.fromhex(checkpoint['signature']),canonical(body))
        except (InvalidSignature,ValueError):issue('witness','Witness signature invalid')
        if body['case_id']!=case:issue('witness','Checkpoint case identifier differs')
        if body['event_count']!=len(events) or body['head']!=previous:issue('witness','Checkpoint count or terminal digest differs')
        if body['payload_sha256']!=actual:issue('witness','Witness payload digest differs')
    gates={g:not any(x['gate']==g for x in issues) for g in ('payload','chain','custody','witness')}
    return dict(case_id=case,decision='CONSISTENT' if all(gates.values()) else 'HOLD',gates=gates,issues=issues,
        actual_payload_sha256=actual,current_holder=holder,event_count=len(events))

SCENARIOS=('clean','payload_changed','event_changed','tail_removed','history_rewritten','checkpoint_swapped','checkpoint_missing','signed_time_conflict','signed_holder_conflict')
def make_case(i,scenario):
    p=package(i)
    if scenario=='clean':pass
    elif scenario=='payload_changed':p['payload']+=' altered'
    elif scenario=='event_changed':p['events'][1]['to_actor']='Unknown'
    elif scenario=='tail_removed':p['events'].pop()
    elif scenario=='history_rewritten':
        # A fully internally coherent alternative history still conflicts with an existing witness.
        p['events'][1]['timestamp']=(BASE+timedelta(hours=i,minutes=6)).isoformat();rechain(p['events'])
    elif scenario=='checkpoint_swapped':p['checkpoint']=package(i+1000)['checkpoint']
    elif scenario=='checkpoint_missing':p['checkpoint']=None
    elif scenario=='signed_time_conflict':
        p['events'][2]['timestamp']=(BASE+timedelta(hours=i,minutes=1)).isoformat();rechain(p['events'])
        p['checkpoint']=seal(p['case_id'],len(p['events']),sha(p['payload'].encode()),p['events'][-1]['digest'])
    elif scenario=='signed_holder_conflict':
        p['events'][2]['from_actor']='Examiner-Z';p['events'][2]['to_actor']='Examiner-Z';rechain(p['events'])
        p['checkpoint']=seal(p['case_id'],len(p['events']),sha(p['payload'].encode()),p['events'][-1]['digest'])
    else:raise ValueError('Invalid synthetic scenario')
    return p
def fixture():
    labels=[('clean',60)]+[(k,15) for k in SCENARIOS if k!='clean']
    s=[k for k,n in labels for _ in range(n)];random.Random(2715).shuffle(s)
    return {f'E-{i:04d}':(scenario,make_case(i,scenario)) for i,scenario in enumerate(s,1)}
CASES=fixture()
def benchmark():
    detail={s:dict(n=0,hold_full=0,hold_hash_only=0,hold_without_witness=0) for s in SCENARIOS}
    for scenario,p in CASES.values():
        g=check(p)['gates'];d=detail[scenario];d['n']+=1;d['hold_full']+=not all(g.values());d['hold_hash_only']+=not (g['payload'] and g['chain']);d['hold_without_witness']+=not all(g[k] for k in ('payload','chain','custody'))
    return dict(population=len(CASES),synthetic_clean=detail['clean']['n'],synthetic_nonclean=len(CASES)-detail['clean']['n'],scenarios=detail,
        holds={k:sum(d[k] for s,d in detail.items() if s!='clean') for k in ('hold_full','hold_hash_only','hold_without_witness')},
        clean_holds={k:detail['clean'][k] for k in ('hold_full','hold_hash_only','hold_without_witness')})
if __name__=='__main__':print(json.dumps(benchmark(),indent=2))
