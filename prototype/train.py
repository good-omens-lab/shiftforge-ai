"""Train on run-level measured data; smoke test uses synthetic data only."""
import argparse, json
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
FEATURES=['machine_id','material','feed_mm_min','spindle_rpm','path_mm']
TARGETS=['duration_min','energy_kwh']
def train(df):
    required=['run_id']+FEATURES+TARGETS
    absent = sorted(set(required)-set(df.columns))
    if absent: raise ValueError('Missing columns: '+', '.join(absent))
    df = df.copy()
    if df[required].isna().any().any(): raise ValueError('Missing values')
    numeric = TARGETS+FEATURES[2:]
    try:
        df[numeric] = df[numeric].apply(pd.to_numeric, errors='raise')
    except (ValueError, TypeError) as exc:
        raise ValueError('Non-numeric measurements') from exc
    if not np.isfinite(df[numeric].to_numpy(dtype=float)).all():
        raise ValueError('Non-finite measurements')
    if (df[numeric]<=0).any().any(): raise ValueError('Nonpositive measurements')
    for col in ["run_id", "machine_id", "material"]:
        df[col] = df[col].astype(str).str.strip()
        if (df[col] == "").any():
            raise ValueError("Blank identifier or category")
    if df.run_id.nunique()<4: raise ValueError('At least four distinct run IDs required')
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(df,groups=df.run_id))
    assert not set(df.iloc[a].run_id)&set(df.iloc[b].run_id)
    X=df[FEATURES]; report={}
    # Calibrate a second model on runs excluded from both fitting and testing.
    fit, cal = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=43)
                    .split(X.iloc[a], groups=df.iloc[a].run_id))
    fit, cal = a[fit], a[cal]
    from sklearn.base import clone
    for target in TARGETS:
        y=df[target]; prep=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),FEATURES[:2])],remainder='passthrough')
        model=make_pipeline(prep,HistGradientBoostingRegressor(random_state=42))
        model.fit(X.iloc[a],y.iloc[a]); pred=model.predict(X.iloc[b]); dummy=DummyRegressor(strategy='median').fit(X.iloc[a],y.iloc[a]); base=dummy.predict(X.iloc[b]); actual = y.iloc[b].to_numpy(dtype=float)
        denom = float(np.abs(actual).sum())
        report[target] = {'mae': mean_absolute_error(actual,pred),
                          'baseline_mae': mean_absolute_error(actual,base),
                          'wape_pct': float(100*np.abs(actual-pred).sum()/denom),
                          'baseline_wape_pct': float(100*np.abs(actual-base).sum()/denom)}
        interval = clone(model).fit(X.iloc[fit], y.iloc[fit])
        residual = np.abs(y.iloc[cal].values - interval.predict(X.iloc[cal]))
        scores = pd.Series(residual).groupby(df.iloc[cal].run_id.values).max()
        rank = int(np.ceil(.9 * (len(scores) + 1)))
        if rank <= len(scores):
            radius = float(np.sort(scores)[rank-1])
            errors = np.abs(actual - interval.predict(X.iloc[b]))
            maxima = pd.Series(errors).groupby(df.iloc[b].run_id.values).max()
            report[target]['interval_90'] = dict(calibration_runs=len(scores), half_width=radius,
                test_run_coverage=float((maxima <= radius).mean()))
        else:
            report[target]['interval_90'] = None
    return {'train_rows':len(a),'test_rows':len(b),'train_runs':int(df.iloc[a].run_id.nunique()),'test_runs':int(df.iloc[b].run_id.nunique()),'metrics':report}
def synthetic():
    r=np.random.default_rng(42); n=240; feed=r.uniform(100,500,n); path=r.uniform(500,3000,n); duration=path/feed+1; power=r.uniform(2,3,n)
    return pd.DataFrame(dict(run_id=np.arange(n)//3,machine_id='demo',material='aluminum',feed_mm_min=feed,spindle_rpm=r.uniform(1000,4000,n),path_mm=path,duration_min=duration,energy_kwh=duration*power/60))
if __name__=='__main__':
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--csv'); g.add_argument('--smoke',action='store_true'); a=p.parse_args(); print(json.dumps({'source':'SYNTHETIC SMOKE TEST' if a.smoke else 'USER SUPPLIED CSV (provenance unverified)',**train(synthetic() if a.smoke else pd.read_csv(a.csv))},indent=2))
