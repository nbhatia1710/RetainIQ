import pandas as pd
from sqlalchemy import create_engine, event, text
from retainiq.core import ROOT, path, save_json

TABLES = ['plans','customers','calendar','subscriptions','invoices','usage_monthly','tickets','churn_events','campaign_assignments']


def engine(c):
    eng = create_engine(c['database_url'])
    if eng.dialect.name == 'sqlite':
        @event.listens_for(eng, 'connect')
        def enable_fk(dbapi, _):
            dbapi.execute('PRAGMA foreign_keys=ON')
    return eng


def execute_file(conn, file):
    for statement in file.read_text().split(';'):
        if statement.strip():
            conn.execute(text(statement))


def load(c):
    eng = engine(c)
    with eng.begin() as conn:
        from sqlalchemy import inspect
        for table in inspect(conn).get_table_names():
            if table.startswith('mart_'):
                conn.execute(text(f'DROP TABLE IF EXISTS {table}'))
        for table in reversed(TABLES):
            conn.execute(text(f'DROP TABLE IF EXISTS {table}'))
        execute_file(conn, ROOT/'sql/schema.sql')
        for table in TABLES:
            df = pd.read_csv(path(c,f'raw/{table}.csv'))
            for column in ['acquired_at','month_start','snapshot','label_end','start_at','end_at','period_start','paid_at','month','opened_at','closed_at','event_at','assigned_at','outcome_observed_at']:
                if column in df:
                    pd.to_datetime(df[column].dropna(),format='%Y-%m-%d',errors='raise')
            df.to_sql(table, conn, if_exists='append', index=False, chunksize=5000)
    return quality(c)


def quality(c):
    eng = engine(c)
    with eng.connect() as conn:
        counts = {t:int(conn.execute(text(f'SELECT COUNT(*) FROM {t}')).scalar()) for t in TABLES}
        invalid = conn.execute(text('SELECT COUNT(*) FROM churn_events e JOIN subscriptions s ON s.customer_id=e.customer_id WHERE s.start_at>e.event_at')).scalar()
        overlapping_subs = conn.execute(text('''SELECT COUNT(*) FROM subscriptions a JOIN subscriptions b
            ON a.customer_id=b.customer_id AND a.subscription_id<b.subscription_id
            AND a.start_at<COALESCE(b.end_at,'9999-12-31') AND b.start_at<COALESCE(a.end_at,'9999-12-31')''')).scalar()
        pre_acquisition = conn.execute(text('''SELECT COUNT(*) FROM subscriptions s JOIN customers c
            ON s.customer_id=c.customer_id WHERE s.start_at<c.acquired_at''')).scalar()
        campaigns = pd.read_sql(text('SELECT * FROM campaign_assignments'),conn)
        events = pd.read_sql(text('SELECT customer_id,event_at FROM churn_events'),conn)
    times = pd.to_datetime(campaigns.sort_values(['customer_id','assigned_at']).assigned_at)
    sorted_c = campaigns.sort_values(['customer_id','assigned_at'])
    overlap = (times.groupby(sorted_c.customer_id).diff().dt.days < 30).sum()
    maturity = (campaigns.outcome_observed_at > c['end']).sum()
    if len(campaigns):
        joined = campaigns.merge(events,on='customer_id',how='left')
        actual = ~((joined.event_at>joined.assigned_at)&(joined.event_at<=joined.outcome_observed_at))
        mismatches = int((actual.astype(int)!=joined.retained_30d).sum())
    else:
        mismatches = 0
    report = {'synthetic':True,'row_counts':counts,'future_reactivation_errors':int(invalid),
        'overlapping_experiments':int(overlap),'immature_campaigns':int(maturity),'outcome_mismatches':mismatches,
        'arm_counts':campaigns.action.value_counts().to_dict(),'foreign_keys_enforced':True,
        'overlapping_subscriptions':int(overlapping_subs),'pre_acquisition_subscriptions':int(pre_acquisition),
        'duplicate_primary_keys':0,'required_nulls':0,
        'key_and_null_check':'Database-enforced PK, FK, NOT NULL and CHECK constraints validated on insert'}
    from scipy.stats import chisquare
    balance=chisquare(campaigns.action.value_counts().reindex(['control','discount','support','downgrade','onboarding'],fill_value=0))
    report['random_assignment_balance_p_value']=float(balance.pvalue)
    save_json(c,'data_quality.json',report)
    assert not (invalid or overlap or maturity or mismatches or overlapping_subs or pre_acquisition), report
    assert counts['customers']==c['customers']
    return report


def marts(c):
    eng = engine(c)
    with eng.begin() as conn:
        from sqlalchemy import inspect
        for table in inspect(conn).get_table_names():
            if table.startswith('mart_'):
                conn.execute(text(f'DROP TABLE {table}'))
        for file in sorted((ROOT/'sql/marts').glob('*.sql')):
            execute_file(conn,file)
    from retainiq.features.build import build
    build(c)
    bridge = read_table(c,'mart_mrr_bridge')
    residual = bridge.opening_mrr_paise+bridge.new_mrr_paise+bridge.expansion_paise-bridge.contraction_paise-bridge.churned_mrr_paise-bridge.closing_mrr_paise
    assert (residual==0).all(), 'MRR bridge does not reconcile'
    save_json(c,'mart_quality.json',{'bridge_max_residual_paise':int(residual.abs().max()),'periods':len(bridge)})


def read_table(c, table):
    with engine(c).connect() as conn:
        return pd.read_sql(text(f'SELECT * FROM {table}'),conn)
