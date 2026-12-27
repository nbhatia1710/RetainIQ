import argparse
import time
import joblib
import pandas as pd
from retainiq.core import config,path,save_json,read_json


def run(command,c):
    if command=='generate':
        from retainiq.data.simulator import generate
        return generate(c)
    if command=='load':
        from retainiq.data.warehouse import load
        return load(c)
    if command=='build-marts':
        from retainiq.data.warehouse import marts
        return marts(c)
    if command=='train':
        from retainiq.models.churn import train
        from retainiq.models.uplift import train as train_uplift
        train(c)
        train_uplift(c)
    elif command=='score':
        from retainiq.models.scoring import score
        return score(c)
    elif command=='optimize':
        from retainiq.optimization.engine import candidates,optimize
        scored=pd.read_csv(path(c,'scored.csv'))
        scored=scored[scored.snapshot==c['as_of']]
        bundle=joblib.load(path(c,'uplift.joblib'))
        cand=candidates(c,scored,bundle)
        cand.to_csv(path(c,'candidates.csv'),index=False)
        selected,summary=optimize(cand,c['budget_paise'],c['capacities'],c['solver_seconds'],c['seed'])
        selected.to_csv(path(c,'selected.csv'),index=False)
        # Output contract includes no-action rows for every eligible decision identity.
        columns=['customer_id','recommended_action','uplift','expected_cost','reserved_cost','margin_loss','incremental_profit','eligibility_reason']
        rec=scored[['customer_id','baseline_risk','conditional_value','run_id']].merge(selected[columns],on='customer_id',how='left')
        rec['recommended_action']=rec.recommended_action.fillna('control')
        rec['eligibility_reason']=rec.eligibility_reason.fillna('No positive-value feasible action selected')
        for col in ['uplift','expected_cost','reserved_cost','margin_loss','incremental_profit']:
            rec[col]=rec[col].fillna(0)
        rec.to_csv(path(c,'recommendations.csv'),index=False)
        save_json(c,'optimization.json',summary)
        scenarios=[]
        for label,b,u,v in [('Budget half',.5,1,1),('Base',1,1,1),('Budget 1.5x',1.5,1,1),('Uplift -50%',1,.5,1),('CLV -25%',1,1,.75)]:
            sc=candidates(c,scored,bundle,uplift_multiplier=u,clv_multiplier=v)
            _,sm=optimize(sc,round(c['budget_paise']*b),c['capacities'],c['solver_seconds'],c['seed'])
            scenarios.append({'scenario':label,**sm})
        pd.DataFrame(scenarios).to_csv(path(c,'sensitivity.csv'),index=False)
        return summary
    elif command=='evaluate':
        from retainiq.evaluation.policies import evaluate
        return evaluate(c)
    elif command=='export':
        from retainiq.analytics.reporting import export
        return export(c)


def main():
    parser=argparse.ArgumentParser(description='RetainIQ synthetic decision pipeline')
    parser.add_argument('command',choices=['generate','load','build-marts','train','score','optimize','evaluate','export','demo'])
    parser.add_argument('--config',default=None)
    args=parser.parse_args()
    c=config(args.config)
    commands=['generate','load','build-marts','train','score','optimize','evaluate','export'] if args.command=='demo' else [args.command]
    timings={}
    for command in commands:
        start=time.perf_counter()
        print(f'[{command}] starting',flush=True)
        run(command,c)
        timings[command]=round(time.perf_counter()-start,3)
        print(f'[{command}] complete in {timings[command]}s',flush=True)
    existing=read_json(c,'timings.json') if path(c,'timings.json').exists() and args.command!='demo' else {}
    save_json(c,'timings.json',{**existing,**timings})


if __name__=='__main__':
    main()
