"""Narrative-only inference; defaults to a dry run of at most three records."""
import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.priority_prediction import NarrativeInput, PriorityPrediction
from app.services.priority_classifier import PriorityClassifier, PrioritySettings, ROOT


class NarrativeRow(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    case_id: str = Field(pattern=r'^MD-SYN-\d{4}$')
    narrative: str = Field(min_length=1,max_length=20000)


class PredictionRow(PriorityPrediction):
    case_id: str


def load_narratives(path):
    rows=[]
    for line in Path(path).read_text().splitlines():
        if not line.strip(): continue
        row=NarrativeRow.model_validate_json(line)
        if not row.narrative.strip():raise ValueError('Blank narrative')
        if re.search(r'\b(?:P[123]_(?:URGENT|PRIORITY|ROUTINE)|MD-[A-Z]\d{2}|H0\d_[A-Z_]+)\b',row.narrative):
            raise ValueError('Narrative contains annotation markers')
        rows.append(row)
    if not rows or len(rows)>200 or len({r.case_id for r in rows})!=len(rows):
        raise ValueError('Expected 1–200 uniquely identified narrative rows')
    return rows


def run(input_path,output,*,limit=3,assessment_date=date(2026,11,15),live=False,
        approve_large_batch=False,classifier=None):
    if not 1<=limit<=200:raise ValueError('Limit must be 1–200')
    if live and limit>3 and not approve_large_batch:
        raise ValueError('More than three live requests requires explicit --approve-large-batch after user approval.')
    input_path=Path(input_path).resolve(); output=Path(output).resolve()
    if output.is_relative_to(ROOT/'datasets') or output.is_relative_to(input_path.parent):
        raise ValueError('Write predictions outside the immutable dataset/input directory.')
    rows=load_narratives(input_path)[:limit]  # Never read cases.jsonl or annotations.jsonl.
    model=classifier or PriorityClassifier()
    if live and not model.settings.api_key.get_secret_value().strip():
        raise ValueError('Missing Eventum/TypeSafe API credentials; no calls made.')
    output.mkdir(parents=True,exist_ok=False)  # Never overwrite previous results.
    manifest=dict(stage='priority_classifier_stage_2',mode='live' if live else 'dry_run',
        selected_case_ids=[r.case_id for r in rows],assessment_date=assessment_date.isoformat(),
        input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),
        rubric_sha256=model.rubric_hash,instructions_sha256=hashlib.sha256(model.instructions.encode()).hexdigest(),
        requested_model=model.settings.model,confidence_threshold=model.settings.confidence_threshold,
        threshold_validated=False,large_batch_explicitly_enabled=approve_large_batch,
        started_at=datetime.now(timezone.utc).isoformat(),
        input_fields_sent=['narrative','assessment_date'],billed_cost_available=False)
    (output/'run_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    # Persist the exact trusted instructions for reproducibility, without a case's private annotations.
    (output/'instructions.txt').write_text(model.instructions)
    (output/'prediction.schema.json').write_text(json.dumps(PredictionRow.model_json_schema(),indent=2)+'\n')
    if not live:return {'mode':'dry_run','selected':len(rows),'api_calls':0}
    errors=0
    with (output/'predictions.jsonl').open('x') as f:
        for row in rows:
            result=model.classify(NarrativeInput(narrative=row.narrative,assessment_date=assessment_date))
            errors+=result.status=='error'
            prediction=PredictionRow(case_id=row.case_id,**result.model_dump())
            f.write(prediction.model_dump_json()+'\n');f.flush()
            if result.error_code in {'authentication_failed','rate_limited'}:
                break  # Avoid repeating account-wide failures; unattempted IDs stay visible in manifest.
    summary={'mode':'live','selected':len(rows),'attempted':sum(1 for _ in (output/'predictions.jsonl').open()),'errors':errors}
    (output/'run_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=ROOT/'datasets/maryland_magi_adults/v0.1.0/narratives.jsonl')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--limit',type=int,default=3)
    p.add_argument('--assessment-date',type=date.fromisoformat,default=date(2026,11,15))
    p.add_argument('--live',action='store_true')
    p.add_argument('--approve-large-batch',action='store_true',help='Use only after explicit approval for >3 live requests.')
    args=p.parse_args()
    try:
        summary=run(args.input,args.output,limit=args.limit,assessment_date=args.assessment_date,
            live=args.live,approve_large_batch=args.approve_large_batch)
    except (ValueError,OSError):
        p.exit(2,'Input/configuration/output validation failed; check narrative-only input, credentials, batch approval and a fresh output path.\n')
    print(json.dumps(summary))
    if summary.get('errors'):raise SystemExit(1)


if __name__=='__main__':main()
