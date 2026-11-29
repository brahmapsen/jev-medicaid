"""Small synthetic evaluation; default measures explicit mock heuristics, not Jev."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
from app.core.config import Settings
from app.services.jev_classifier import JevClassifier

DATA=Path(__file__).resolve().parents[1]/'app/data/evaluations/jev_synthetic_v1.json'


def evaluate(settings,dataset=None,*,classifier=None):
    dataset=dataset or json.loads(DATA.read_text())
    if dataset.get('syntheticOnly') is not True: raise ValueError('Only the labeled fictional dataset is supported.')
    classifier=classifier or JevClassifier(settings)
    results=[]
    for example in dataset['examples']:
        result=classifier.classify(example['task'],text=example.get('text',''),facts=example.get('facts'),risk_flags=example.get('riskFlags',[]))
        results.append({'id':example['id'],'task':example['task'],'expected':example['expected'],'correct':result.label==example['expected'] and result.status!='not_evaluated','result':result.model_dump(mode='json',by_alias=True)})
    def metrics(rows):
        evaluated=[r for r in rows if r['result']['status']!='not_evaluated']
        correct=sum(r['correct'] for r in rows)
        return {'total':len(rows),'evaluated':len(evaluated),'notEvaluated':len(rows)-len(evaluated),'correct':correct,
            'accuracyAllExamples':correct/len(rows) if rows else None,'accuracyEvaluated':correct/len(evaluated) if evaluated else None,
            'uncertainLabels':sum(r['result']['label']=='Uncertain' for r in rows),'humanReviewRequired':sum(r['result']['humanReviewRequired'] for r in rows),
            'disagreements':[{'id':r['id'],'expected':r['expected'],'actual':r['result']['label'],'status':r['result']['status']} for r in rows if not r['correct']]}
    return {'datasetId':dataset['datasetId'],'mode':settings.jev_mode,'evaluatedAt':datetime.now(timezone.utc).isoformat(),
        'limitation':'Small hand-labeled synthetic sample; no production-level accuracy claim. Mock mode evaluates heuristics, not AI. Operational routing labels can be debatable.',
        'metrics':metrics(results),'byTask':{task:metrics([r for r in results if r['task']==task]) for task in ['document_type','follow_up']},'examples':results}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Explicitly call Jev on the 18 fictional examples; incurs provider usage.')
    parser.add_argument('--output')
    args=parser.parse_args()
    settings=Settings(jev_mode='live' if args.live else 'deterministic_mock')
    if args.live and not settings.typesafe_api_key.get_secret_value(): parser.error('Set TYPESAFE_API_KEY in private .env first.')
    report=evaluate(settings)
    if args.output: Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='examples'},indent=2))
