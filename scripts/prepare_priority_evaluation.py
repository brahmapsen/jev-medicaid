import argparse,json
from pathlib import Path
from benchmark.data import prepare,ROOT


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'evaluation')
    args=p.parse_args();args.output.mkdir(exist_ok=True,parents=True)
    for name in ['splits.json','data_audit.json']:
        if (args.output/name).exists():p.error('Prepared split already exists; use a new output directory to preserve the freeze.')
    split,audit=prepare()
    for name,data in [('splits.json',split),('data_audit.json',audit)]:
        (args.output/name).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'group_count':split['group_count'],'distributions':split['distributions'],
        'near_duplicate_pairs':len(audit['near_duplicate_pairs']),'possible_contamination':audit['possible_test_contamination']}))


if __name__=='__main__':main()
