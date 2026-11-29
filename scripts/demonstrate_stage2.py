"""Demonstrate core endpoints on a running local or explicitly supplied demo API."""
import argparse
import json
from urllib.request import Request, urlopen


def demonstrate(base: str):
    def call(path,method='GET',body=None):
        request=Request(base.rstrip('/')+path,method=method,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=15) as response: return json.load(response)
    health=call('/health')
    if not health.get('demoOnly'): raise RuntimeError('Refusing a non-demo service.')
    status=call('/api/v1/demo/status')
    summary=call('/api/v1/dashboard/summary')
    cases=call('/api/v1/cases')
    first=call('/api/v1/cases/CASE-001')
    assessment=call('/api/v1/cases/CASE-001/assess','POST')
    income=call('/api/v1/cases/CASE-003/assess','POST')
    history=call('/api/v1/cases/CASE-001/assessments')
    assert len(cases)==32 and first['beneficiaryName']=='Alex Morgan (fictional)'
    assert any(a['id']==assessment['id'] for a in history)
    result={
        'health':health,'demoStatus':status,'dashboard':summary,
        'case001':{k:first[k] for k in ['caseId','beneficiaryName','renewalDueDate','renewalStatus','priority','priorityReasons']},
        'assessment001':{k:assessment[k] for k in ['id','caseId','referenceDate','riskFlags','priority','recommendedActions','classifications','workflowTrace']},
        'incomeChangeScenario':{k:income[k] for k in ['caseId','riskFlags','priority']},
        'case001AssessmentHistoryCount':len(history),
        'highPriorityWorklistCount':len(call('/api/v1/worklist?priority=High')),
    }
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--base-url',default='http://127.0.0.1:8001')
    parser.add_argument('--output',help='Optional JSON output file (contains fictional demo results only).')
    args=parser.parse_args()
    result=json.dumps(demonstrate(args.base_url),indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(result+'\n')
    print(result)
