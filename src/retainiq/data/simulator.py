"""Seeded, vectorized monthly subscription simulator. Oracle is evaluation-only."""
import numpy as np
import pandas as pd
from scipy.special import expit
from retainiq.core import ACTIONS, path, save_json, metadata


def generate(c):
    rng = np.random.default_rng(c['seed'])
    n = c['customers']
    months = pd.date_range(c['start'], c['end'], freq='MS')
    ids = np.arange(1, n + 1)
    acquisition = rng.integers(0, len(months), n)
    acquisition[:n // 8] = 0
    channel = rng.choice(['Organic', 'Paid search', 'Partner', 'Referral'], n, p=[.30,.35,.15,.20])
    segment = rng.choice(['Solo', 'SMB', 'Mid-market'], n, p=[.45,.40,.15])
    plan = np.where(segment == 'Solo', 1, np.where(segment == 'SMB', 2, 3))
    preference = rng.normal(0, .8, n)
    price_sensitivity = rng.beta(2, 3, n)
    active = np.zeros(n, dtype=bool)
    churn_date = np.full(n, '', dtype=object)
    previous_usage = rng.uniform(8, 35, n)
    subscription_start = np.array([months[k].strftime('%Y-%m-%d') for k in acquisition], dtype=object)
    plans = pd.DataFrame(c['plans'])
    prices = np.r_[0, plans.monthly_price_paise.to_numpy()]
    customers = pd.DataFrame({'customer_id': ids, 'acquired_at': subscription_start,
        'channel': channel, 'region': rng.choice(['North','South','East','West'], n), 'segment': segment})
    tables = {k: [] for k in ['subscriptions','invoices','usage_monthly','tickets','churn_events','campaign_assignments']}
    oracle = []
    for k, month in enumerate(months):
        snapshot = month + pd.offsets.MonthEnd(0)
        active |= acquisition == k
        # Apply prior-month cancellations before accruing the next period's active MRR.
        canceled = active & (churn_date != '') & (churn_date <= snapshot.strftime('%Y-%m-%d'))
        for i in np.flatnonzero(canceled):
            tables['subscriptions'].append((len(tables['subscriptions'])+1, int(ids[i]), int(plan[i]), subscription_start[i], churn_date[i], 'canceled'))
            tables['churn_events'].append((len(tables['churn_events'])+1, int(ids[i]), churn_date[i], rng.choice(['value','payment','support','fit'])))
        # Invoices below cover opening customers including customers who cancel during this month.
        opening = active.copy()
        active[canceled] = False
        movers = active & (acquisition < k) & (rng.random(n) < .018)
        for i in np.flatnonzero(movers):
            new_plan = int(np.clip(plan[i] + rng.choice([-1,1]), 1, 3))
            if new_plan != plan[i]:
                tables['subscriptions'].append((len(tables['subscriptions'])+1, int(ids[i]), int(plan[i]), subscription_start[i], month.strftime('%Y-%m-%d'), 'changed'))
                plan[i] = new_plan
                subscription_start[i] = month.strftime('%Y-%m-%d')
        ix = np.flatnonzero(opening)
        tenure = k - acquisition[ix]
        season = 1 + .12 * np.sin(2*np.pi*k/12)
        sessions = rng.poisson(np.clip((18 + 6*plan[ix] + 8*preference[ix])*season*(1-np.minimum(tenure,24)*.009), 1, 120))
        trend = sessions / np.maximum(previous_usage[ix], 1) - 1
        friction = rng.random(len(ix)) < expit(-2.0 - .4*preference[ix])
        failed = rng.random(len(ix)) < (.04 + .07*price_sensitivity[ix])
        active_days = np.minimum(rng.binomial(28, np.clip(sessions/50, .02, .98)), 28)
        for j,i in enumerate(ix):
            cid = int(ids[i])
            tables['usage_monthly'].append((cid, month.strftime('%Y-%m-%d'), int(sessions[j]), int(active_days[j]), int(sessions[j]*rng.integers(1,7))))
            tables['invoices'].append((len(tables['invoices'])+1, cid, month.strftime('%Y-%m-%d'), int(prices[plan[i]]), None if failed[j] else (month+pd.Timedelta(days=3)).strftime('%Y-%m-%d'), 'failed' if failed[j] else 'paid', 0))
            if friction[j]:
                opened = month + pd.Timedelta(days=int(rng.integers(1,20)))
                closed = opened + pd.Timedelta(days=int(rng.integers(1,25)))
                tables['tickets'].append((len(tables['tickets'])+1,cid,opened.strftime('%Y-%m-%d'),closed.strftime('%Y-%m-%d'),'billing' if failed[j] else 'product',int(rng.integers(1,4)), int(rng.integers(1,6))))
        # At month-end only still-active customers enter the next 30-day decision population.
        mask = active[ix]
        ax = ix[mask]
        s, t, f, pay = sessions[mask], trend[mask], friction[mask], failed[mask]
        age = k - acquisition[ax]
        hazard = np.clip(expit(-3.25 - .5*preference[ax] + .9*(s<12) + .65*(t<-.3) + .9*f + 1.25*pay + .6*price_sensitivity[ax] + .3*(age<3)), .008, .7)
        effects = np.column_stack([np.zeros(len(ax)), .025 + .10*price_sensitivity[ax] - .045*(s>35), .12*f - .012*(~f), .055*(plan[ax]>1) - .04*(s>40), .13*(age<3) - .018*(age>=3)])
        retained_probs = np.clip((1-hazard)[:,None] + effects, .02, .995)
        arms = np.zeros(len(ax), dtype=int)
        assigned = (rng.random(len(ax)) < .65) if k % 2 == 0 else np.zeros(len(ax), dtype=bool)
        arms[assigned] = rng.integers(0,5,assigned.sum())
        retained = rng.random(len(ax)) < retained_probs[np.arange(len(ax)), arms]
        for j,i in enumerate(ax):
            if not retained[j]:
                churn_date[i] = (snapshot + pd.Timedelta(days=int(rng.integers(max(1,31-snapshot.day),29)))).strftime('%Y-%m-%d')
            if assigned[j] and snapshot + pd.Timedelta(days=30) <= pd.Timestamp(c['end']):
                action = ACTIONS[arms[j]]
                cost = 0 if action == 'control' else c['actions'][action]['cost_paise']
                if action == 'discount':
                    cost = round(prices[plan[i]] * c['actions']['discount']['discount_fraction']) * int(retained[j])
                aid = len(tables['campaign_assignments'])+1
                tables['campaign_assignments'].append((aid,int(ids[i]),snapshot.strftime('%Y-%m-%d'),action,.2,int(cost),int(retained[j]),(snapshot+pd.Timedelta(days=30)).strftime('%Y-%m-%d')))
                oracle.append((aid, float(hazard[j]), *retained_probs[j].tolist()))
        previous_usage[ix] = sessions
    for i in np.flatnonzero(active):
        # Cancellations beyond historical end are censored, never persisted as known future events.
        tables['subscriptions'].append((len(tables['subscriptions'])+1,int(ids[i]),int(plan[i]),subscription_start[i],None,'active'))
    cols = {
      'subscriptions':['subscription_id','customer_id','plan_id','start_at','end_at','status'],
      'invoices':['invoice_id','customer_id','period_start','amount_paise','paid_at','status','refund_paise'],
      'usage_monthly':['customer_id','month','sessions','active_days','feature_events'],
      'tickets':['ticket_id','customer_id','opened_at','closed_at','category','severity','csat'],
      'churn_events':['event_id','customer_id','event_at','reason'],
      'campaign_assignments':['assignment_id','customer_id','assigned_at','action','propensity','cost_paise','retained_30d','outcome_observed_at']}
    raw = path(c, 'raw')
    raw.mkdir(exist_ok=True)
    customers.to_csv(raw/'customers.csv', index=False)
    plans.to_csv(raw/'plans.csv', index=False)
    for name, rows in tables.items():
        pd.DataFrame(rows, columns=cols[name]).to_csv(raw/f'{name}.csv', index=False)
    pd.DataFrame({'month_start':months.strftime('%Y-%m-%d'), 'snapshot':(months+pd.offsets.MonthEnd(0)).strftime('%Y-%m-%d'), 'label_end':(months+pd.offsets.MonthEnd(0)+pd.Timedelta(days=30)).strftime('%Y-%m-%d')}).to_csv(raw/'calendar.csv',index=False)
    pd.DataFrame(oracle,columns=['assignment_id','latent_risk',*['oracle_'+a for a in ACTIONS]]).to_csv(path(c,'oracle_evaluation_only.csv'),index=False)
    save_json(c, 'run.json', metadata(c))
    return {name:len(rows) for name,rows in tables.items()}
