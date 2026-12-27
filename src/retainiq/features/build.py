import pandas as pd
from retainiq.core import path, save_json
from retainiq.data.warehouse import read_table

NUMERIC = ['plan_id','mrr_paise','contribution_paise','tenure_days','sessions_30d','sessions_60d',
           'sessions_90d','active_days','feature_events','usage_trend','open_tickets','payment_failures','recent_payment_failure']
CATEGORICAL = ['channel','region','segment']
FEATURES = NUMERIC + CATEGORICAL


def build(c):
    df = read_table(c,'mart_customer_features')
    df['tenure_days'] = (pd.to_datetime(df.snapshot)-pd.to_datetime(df.acquired_at)).dt.days
    df['feature_available_at'] = df.snapshot
    df['label_mature'] = df.label_end<=c['end']
    assert not any(any(b in f for b in ['oracle','latent','churn','retained','outcome']) for f in FEATURES)
    assert not df[FEATURES].isna().any().any()
    df.to_csv(path(c,'features.csv'),index=False)
    save_json(c,'feature_schema.json',{'features':FEATURES,'numeric':NUMERIC,'categorical':CATEGORICAL,
        'availability':'UTC month-end; current and previous 2 calendar months; 30/60/90 names denote monthly approximations',
        'excluded':['churn_30d','assigned_action','label_end','oracle variables','customer_id'],
        'rows':len(df),'mature_rows':int(df.label_mature.sum())})
    return df


def splits(df,c,untreated=True):
    d = df[df.label_mature.astype(bool)].copy()
    if untreated:
        d = d[d.assigned_action.isin(['unassigned','control'])]
    return (d[d.snapshot<=c['train_end']],
            d[d.snapshot.between(c['validation_start'],c['validation_end'])],
            d[d.snapshot.between(c['test_start'],c['test_end'])])
