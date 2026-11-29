"""Six reproducible API scenarios in a disposable local schema; mocks only."""
import argparse
from datetime import timedelta
import json
from pathlib import Path
import pymupdf
from app.core.config import Settings
from scripts.demonstrate_stage3 import temporary_demo_client,call_json,known_sample_rule,SAMPLE


def fictional_pdf(text):
    document=pymupdf.open();page=document.new_page();page.insert_text((50,50),text);content=document.tobytes();document.close();return content


def demonstrate(*,approve_demo_rule=False):
    settings=Settings(_env_file=None,jev_mode='deterministic_mock',openai_mode='deterministic_mock')
    with temporary_demo_client(settings) as (client,headers):
        def call(method,path,**kwargs): return call_json(client,headers,method,path,**kwargs)
        def assess(cid): return call('POST',f'/api/v1/cases/{cid}/assess')
        def upload(rid,text):
            return call('POST','/api/v1/cases/CASE-001/documents',data={'fictional':'true','requirementId':rid},files={'file':('fictional-example.pdf',fictional_pdf(text),'application/pdf')})
        results={'mode':'deterministic_mock','storage':'Disposable local schema, removed after scenarios. No Supabase or existing RiskSignal data touched.'}
        first=assess('CASE-001')
        assert first['priority']=='High' and 'missing_documents' in first['riskFlags']
        results['1_five_day_missing_income']={'caseId':'CASE-001','priority':first['priority'],'riskFlags':first['riskFlags']}
        due=(settings.demo_reference_date+timedelta(days=25)).isoformat()
        call('PATCH','/api/v1/cases/CASE-004/facts',json={'fictional':True,'renewalDueDate':due,'note':'Configure the explicit fictional 25-day scenario.'})
        complete=assess('CASE-004')
        assert complete['priority']=='Low' and 'missing_documents' not in complete['riskFlags']
        results['2_twenty_five_day_complete']={'caseId':'CASE-004','dueDate':due,'priority':complete['priority'],'riskFlags':complete['riskFlags']}
        call('POST','/api/v1/beneficiary/CASE-002/messages',json={'fictional':True,'actor':'Beneficiary','text':'My fictional monthly income changed to 2300 dollars.'})
        call('PATCH','/api/v1/cases/CASE-002/facts',json={'fictional':True,'incomeCurrent':2300,'note':'Record reported synthetic income for caseworker verification.'})
        income=assess('CASE-002');assert 'income_changed' in income['riskFlags']
        results['3_reported_income_change']={'caseId':'CASE-002','riskFlags':income['riskFlags']}
        upload('CASE-001-DOC-1','FICTIONAL recipe for soup: 2 cups water and tomatoes.')
        unrelated=call('POST','/api/v1/documents/CASE-001-DOC-1/classify',json={'fictional':True,'task':'evidence_sufficiency'})
        assert unrelated['label']=='Unrelated' and unrelated['humanReviewRequired']
        results['4_unrelated_uploaded_evidence']=unrelated
        call('PATCH','/api/v1/cases/CASE-001/documents/CASE-001-DOC-1/review',json={'status':'Needs Correction','note':'Recipe does not address this fictional income request.'})
        for rid,text in [('CASE-001-DOC-1','FICTIONAL current pay stub: gross wages 1800 dollars.'),('CASE-001-DOC-2','FICTIONAL household roster: 2 family members.')]:
            upload(rid,text)
            call('PATCH',f'/api/v1/cases/CASE-001/documents/{rid}/review',json={'status':'Accepted','note':'Caseworker reviewed the fictional example against the request.'})
        for task in call('GET','/api/v1/follow-ups?caseId=CASE-001&status=Pending'):
            call('PATCH',f"/api/v1/follow-ups/{task['id']}",json={'status':'Completed','note':'Fictional documentation follow-up resolved.'})
        resolved=assess('CASE-001')
        assert resolved['priority']=='Medium' and 'missing_documents' not in resolved['riskFlags']
        results['5_resolved_recalculated']={'caseId':'CASE-001','beforePriority':first['priority'],'afterPriority':resolved['priority'],'riskFlags':resolved['riskFlags']}
        policy=call('POST','/api/v1/policies/upload',files={'file':('fictional.txt',SAMPLE.read_bytes(),'text/plain')},data={'title':'FICTIONAL Stage 4 demonstration','fictional':'true'})
        staged=assess('CASE-001');assert staged['riskFlags']==resolved['riskFlags']
        result={'policyId':policy['id'],'candidateStatuses':[c['status'] for c in policy['candidates']],'flagsBeforeApproval':staged['riskFlags'],'approved':False}
        if approve_demo_rule:
            candidate=next(c for c in policy['candidates'] if known_sample_rule(c))
            call('POST',f"/api/v1/rules/{candidate['ruleId']}/approve",json={'version':1,'reviewer':'Explicit scripted fictional-sample reviewer','reviewNote':'--approve-demo-rule explicitly simulates review of the exact known fictional condition only.'})
            after=assess('CASE-001');assert 'enhanced_demo_follow_up' in after['riskFlags']
            result.update(approved=True,ruleId=candidate['ruleId'],flagsAfterApproval=after['riskFlags'])
        results['6_policy_ingestion_and_review']=result
        results['dashboard']=call('GET','/api/v1/dashboard/summary')
        audit=call('GET','/api/v1/audit?limit=200')
        results['audit']={'count':len(audit),'actions':sorted({r['action'] for r in audit})}
        results['health']=call('GET','/health')
        return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approve-demo-rule',action='store_true',help='Explicitly simulate review of the exact known fictional policy, only in the disposable schema.')
    parser.add_argument('--output')
    args=parser.parse_args()
    result=demonstrate(approve_demo_rule=args.approve_demo_rule)
    output=json.dumps(result,indent=2)
    if args.output: Path(args.output).write_text(output+'\n')
    print(output)
