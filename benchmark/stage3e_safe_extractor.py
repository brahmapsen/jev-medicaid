"""Stage 3E-C task-scoped extension evidence on the frozen routing contract."""
import re
from datetime import date, datetime

from benchmark.stage3b_pipeline import extract as frozen_extract, fact, policy_context

MONTH = (r'January|February|March|April|May|June|July|August|September|October|November|December')
DATE = rf'(?:\d{{4}}-\d{{2}}-\d{{2}}|(?:{MONTH}) \d{{1,2}}, \d{{4}})'
MARKER = re.compile(
    r'(?:^|(?<=[.!?;])\s+)(?:pending action(?: for the [^.]+\.)?\s*:?|required action:|'
    r'outstanding verification:|documents still needed:|the (?:worker|beneficiary) still needs to)\s+([^.!?]+)',
    re.I)
RENEWAL = r'renewal(?: response| submission| signature)?'
PROOF = r'(?:(?:income|residency|identity|household) verification|verification|proof(?: response| deadline)?|documents?)'
APPLICATION = r'(?:application (?:processing|determination|decision)|processing (?:due date|deadline))'
TYPED = tuple((kind,re.compile(rf'\b(?P<task>{topic})\b\s+(?:(?:is|must|will|be|currently|still)\s+)*(?:due(?: date)?(?: is)?|'
             rf'(?:be )?completed by|no later than|deadline(?: is)?)\s*:?\s*(?P<date>{DATE})',re.I))
              for kind,topic in (('renewal',RENEWAL),('proof',PROOF),('application',APPLICATION)))
ACTION = re.compile(rf'\bcurrent action date(?: is)?\s*:?\s*(?P<date>{DATE})(?P<qualifier>[^.;]*)',re.I)
OBLIGATION = re.compile(rf'\b(?:agency notice requires\s+(?:submission|response)|'
                        rf'(?:the )?(?:required action|beneficiary)\s+must\s+(?:be completed|respond|submit))'
                        rf'\s+(?:by|no later than)\s+(?P<date>{DATE})',re.I)
EXTENSIONS = (
    ('application', re.compile(rf'\b(?P<task>application processing|processing)(?: deadline)? extension '
                               rf'from (?P<old>{DATE}) to (?P<date>{DATE})', re.I)),
    ('application', re.compile(rf'\b(?P<task>application (?:processing|decision|determination)) deadline '
                               rf'(?:was |is )?extended from (?P<old>{DATE}) to (?P<date>{DATE})', re.I)),
    ('renewal', re.compile(rf'\b(?P<task>renewal (?:response|submission))(?: deadline)? '
                           rf'(?:was |is )?extended from (?P<old>{DATE}) to (?P<date>{DATE})',re.I)),
    ('proof', re.compile(rf'\b(?P<task>{PROOF})(?: submission)?(?: deadline)? '
                         rf'(?:was |is )?extended from (?P<old>{DATE}) to (?P<date>{DATE})',re.I)),
    ('proof', re.compile(rf'\b(?P<task>proof response) formerly due (?P<old>{DATE}) '
                         rf'is separately extended to (?P<date>{DATE})',re.I)),
)
EXTENSION_MENTION = re.compile(r'\b(?:extensions?|extended|rescheduled)\b',re.I)
EFFECTIVE = re.compile(rf'\b(?:effective(?: on)?|takes? effect(?: on)?|starting(?: on)?) (?P<date>{DATE})',re.I)
APPOINTMENT_EXTENSION = re.compile(r'\b(?:appointment|visit|consultation)\b',re.I)
AFFIRMATIVE_SOURCE = re.compile(r'\b(?:agency|designee|notice|confirmed|approved|documented)\b',re.I)
UNCERTAIN_EXTENSION = re.compile(r'\b(?:requested|proposed|possible|unconfirmed|unapproved|denied|'
                                 r'not (?:approved|confirmed)|may be extended)\b',re.I)
DECISION = re.compile(rf'\b(?:records|recorded) (?P<date>{DATE}) as the pending decision target',re.I)
SIGNED = re.compile(r'\breceived a signed application\b|\bsigned application was (?:filed|received)\b',re.I)
MISSING = re.compile(r'signed receipt date is missing|operative deadline (?:is )?(?:unknown|missing)|conflicting (?:deadline|dates?)',re.I)
PAST = re.compile(r'\b(?:historical|superseded|former|previously due|no longer due|was due)\b',re.I)
DONE = re.compile(r'\b(?:all (?:work|tasks?) (?:is |are )?complete|no (?:work|action|task) remains|no pending action)\b',re.I)
CLOSURE = re.compile(r'\b(?P<name>renewal response|income verification|residency verification|identity verification|'
                     r'household verification|proof response|verification|application determination)\b'
                     r'\s+(?:was |is |has been )?(?:already )?(?:completed|closed|submitted)\b',re.I)
CONSEQUENCE = re.compile(r'\b(?:coverage (?:is|was) interrupted|failure to respond may interrupt coverage)\b',re.I)


def parse_date(text):
    try:
        return date.fromisoformat(text) if text[0].isdigit() else datetime.strptime(text,'%B %d, %Y').date()
    except ValueError:
        return None


def kind_of(text):
    if re.search(r'\b(?:application|determination|decision target)\b',text,re.I):
        return 'application'
    if re.search(r'\b(?:verification|proof|documents?)\b',text,re.I):
        return 'proof'
    if re.search(r'\brenewal\b',text,re.I):
        return 'renewal'
    return None


def task_key(kind, name):
    return {'application':'application processing','renewal':'renewal response'}.get(kind,name.lower())


def extract(narrative, assessment_date):
    preexisting = frozen_extract(narrative, assessment_date)
    observed = date.fromisoformat(assessment_date)
    clauses = re.split(r'(?<=[.!?;])\s+',narrative)
    marker = MARKER.search(narrative)
    task = marker[1].strip() if marker else preexisting['pending_task']['value']
    task_evidence = marker[0].strip() if marker else preexisting['pending_task']['evidence']
    status = 'complete' if DONE.search(narrative) else 'pending' if task else None
    main_kind = kind_of(task or '')
    signed = bool(SIGNED.search(narrative))
    candidates, extensions, ambiguous = [], [], set()
    closures = {m['name'].lower() for m in CLOSURE.finditer(narrative)}

    def add(kind, match, clause, *, intrinsic=False):
        day = parse_date(match['date'])
        old = parse_date(match['old']) if 'old' in match.groupdict() else None
        explicit_link = bool(re.search(r'for this unfinished action|for the unfinished|open renewal response',clause,re.I))
        same_task = bool(kind and (main_kind==kind or re.search(
            {'renewal':RENEWAL,'proof':PROOF,'application':r'application|determination'}[kind],task or '',re.I)))
        administrative_source = bool(re.search(r'agency notice|pending decision target|documented .*extension',clause,re.I))
        local_link = explicit_link or (intrinsic and administrative_source)
        # Candidate tasks are derived from a stated administrative requirement.
        # A bare action date needs explicit linkage as well as a pending task.
        linked = bool(kind and status=='pending' and (local_link or same_task)
                      and (kind!='application' or signed))
        named = (match.groupdict().get('task') or
                 {'renewal':'renewal response','proof':'proof response','application':'application determination'}.get(kind,'')).lower()
        closed = (named in closures or (kind=='proof' and closures & {'verification','proof response'})
                  or (kind=='application' and 'application determination' in closures)
                  or (kind=='renewal' and 'renewal response' in closures))
        if closed and old is None:
            return None
        if old is not None:
            linked = linked and day is not None and day>old and not closed
        label = {'renewal':'Complete the renewal response','proof':'Submit the requested verification',
                 'application':'Complete the application determination'}.get(kind)
        candidate = dict(kind=kind,task_key=task_key(kind,named),date=day.isoformat() if day else None,evidence=clause,
            task=(task if main_kind==kind or (local_link and not intrinsic) else label) if linked else None,
            task_status='pending' if linked else 'unresolved',
            task_link=linked and day is not None, uncertainty='none_recorded' if linked and day else 'not_established',
            coverage_consequence=CONSEQUENCE.search(clause)[0] if CONSEQUENCE.search(clause) else None,
            assessment_date=assessment_date, days_remaining=(day-observed).days if linked and day else None)
        if old is not None:
            candidate['replaces_date']=old.isoformat()
        if closed:
            candidate.update(task_status='completed', uncertainty='closed_task')
        candidates.append(candidate)
        return candidate

    for clause in clauses:
        if EXTENSION_MENTION.search(clause):
            matched = next(((k,m) for k,p in EXTENSIONS if (m:=p.search(clause))),None)
            kind=matched[0] if matched else None
            event=dict(evidence=clause,kind=kind,task_key=None,original_date=None,extended_date=None)
            effective=EFFECTIVE.search(clause)
            effective_date=parse_date(effective['date']) if effective else None
            if effective and not effective_date:
                event['status']='unresolved'
            elif effective_date and effective_date>observed:
                event['status']='not_yet_effective'
            elif APPOINTMENT_EXTENSION.search(clause):
                event['status']='unresolved' if matched else 'unrelated_appointment'
            elif re.search(r'\b(?:historical|superseded|expired|rescinded|previously extended)\b',clause,re.I):
                event['status']='historical'
            elif matched:
                _,match=matched
                old=parse_date(match['old'])
                new=parse_date(match['date'])
                event.update(task_key=task_key(kind,match['task']),original_date=old.isoformat() if old else None,
                             extended_date=new.isoformat() if new else None)
                sourced=AFFIRMATIVE_SOURCE.search(clause) or 'formerly due' in match[0].lower()
                candidate=(add(kind,match,clause,intrinsic=True)
                           if old and new and sourced and not UNCERTAIN_EXTENSION.search(clause) else None)
                if candidate and candidate['task_link']:
                    event['status']='linked'
                elif candidate and candidate['task_status']=='completed':
                    event['status']='closed_task'
                else:
                    event['status']='unresolved'
            else:
                event['status']='unresolved'
            if event['status']=='unresolved':
                ambiguous.add(kind or kind_of(clause))
            extensions.append(event)
            continue
        if PAST.search(clause):
            continue
        if re.search(r'\b(?:appointment|case log|notice was issued|contact note)\b',clause,re.I) and not re.search(
                r'\b(?:agency notice requires|for this unfinished action)\b',clause,re.I):
            continue
        for kind,pattern in TYPED:
            for match in pattern.finditer(clause):
                add(kind,match,clause,intrinsic=True)
        for match in DECISION.finditer(clause):
            add('application',match,clause,intrinsic=True)
        for match in ACTION.finditer(clause):
            qualifier=match['qualifier']
            kind=kind_of(qualifier)
            sourced=bool(re.search(r'notice|confirmed processing',clause,re.I))
            add(kind or (main_kind if sourced else None), match, clause)
        for match in OBLIGATION.finditer(clause):
            add(kind_of(clause) or main_kind,match,clause)
    replacements={}
    for c in candidates:
        if c['task_link'] and c.get('replaces_date'):
            replacements.setdefault((c['kind'],c['task_key'],c['replaces_date']),set()).add(c['date'])
    ambiguous.update(key[0] for key,values in replacements.items() if len(values)>1)
    for event in extensions:
        if event['status']=='linked' and (event['kind'] in ambiguous or None in ambiguous):
            event['status']='unresolved'
    live=[]
    for c in candidates:
        if c['task_status']=='completed':
            continue
        if (c['kind'],c['task_key'],c['date']) in replacements and c['kind'] not in ambiguous and None not in ambiguous:
            continue
        if c['task_link'] and (c['kind'] in ambiguous or None in ambiguous):
            c.update(task_link=False,task_status='unresolved',days_remaining=None,uncertainty='extension_scope_unresolved')
        if not any(x['kind']==c['kind'] and x['task_key']==c['task_key'] and x['date']==c['date'] and x['task_link']==c['task_link'] for x in live):
            live.append(c)
    if re.search(r'\b(?:conflicting (?:deadlines?|dates?)|not clear which deadline)\b',narrative,re.I):
        for c in live:
            c.update(task_link=False,task_status='unresolved',days_remaining=None,uncertainty='conflicting_dates')
    for key in {(c['kind'], c['task_key']) for c in live}:
        same=[c for c in live if (c['kind'],c['task_key'])==key and c['task_link']]
        if len({c['date'] for c in same})>1:
            for c in same:
                c.update(task_link=False,task_status='unresolved',days_remaining=None,uncertainty='competing_same_task_dates')
    for event in extensions:
        if event['status']=='linked' and not any(
            c['task_link'] and c['kind']==event['kind'] and c['task_key']==event['task_key']
            and c.get('replaces_date')==event['original_date'] and c['date']==event['extended_date']
            for c in live
        ):
            # A linked date may itself be superseded by an explicit later extension.
            key=(event['kind'],event['task_key'],event['extended_date'])
            event['status']='superseded' if key in replacements else 'unresolved'
            if event['status']=='unresolved':
                ambiguous.add(event['kind'])
    earliest=min((c for c in live if c['task_link']),key=lambda c:c['date'],default=None)
    unresolved=bool(status!='complete' and (ambiguous or MISSING.search(narrative) or
                (status=='pending' and main_kind=='application' and earliest is None) or
                any(not c['task_link'] and (earliest is None or c['date'] is None or c['date']<=earliest['date']) for c in live)))
    return preexisting | dict(
        pending_task=fact(task,task_evidence),
        task_completion_status=fact(status,task_evidence),
        operative_deadline=fact(earliest['date'] if earliest else None,earliest['evidence'] if earliest else None,
                                status='derived',source='rubric operative deadline definition'),
        days_remaining=fact(earliest['days_remaining'] if earliest else None,earliest['evidence'] if earliest else None,
                            status='derived',source='calendar-day difference'),
        deadline_candidates=live,extension_links=extensions,deadline_link_unresolved=unresolved)


def evidence(narrative, assessment_date, catalog):
    return dict(narrative=narrative,assessment_date=assessment_date,
                extracted_facts=extract(narrative,assessment_date),
                policy_findings=policy_context(narrative,assessment_date,catalog))
