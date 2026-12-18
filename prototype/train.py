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
    if df[required].isna().any().any(): raise ValueError('Missing values')
    if (df[TARGETS+FEATURES[2:]]<=0).any().any(): raise ValueError('Nonpositive measurements')
    a,b=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(df,groups=df.run_id))
    assert not set(df.iloc[a].run_id)&set(df.iloc[b].run_id)
    X=df[FEATURES]; report={}
    for target in TARGETS:
        y=df[target]; prep=ColumnTransformer([('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),FEATURES[:2])],remainder='passthrough')
        model=make_pipeline(prep,HistGradientBoostingRegressor(random_state=42))
        model.fit(X.iloc[a],y.iloc[a]); pred=model.predict(X.iloc[b]); dummy=DummyRegressor(strategy='median').fit(X.iloc[a],y.iloc[a]); base=dummy.predict(X.iloc[b]); report[target]={'mae':mean_absolute_error(y.iloc[b],pred),'baseline_mae':mean_absolute_error(y.iloc[b],base)}
    return {'train_rows':len(a),'test_rows':len(b),'metrics':report}
def synthetic():
    r=np.random.default_rng(42); n=240; feed=r.uniform(100,500,n); path=r.uniform(500,3000,n); duration=path/feed+1; power=r.uniform(2,3,n)
    return pd.DataFrame(dict(run_id=np.arange(n)//3,machine_id='demo',material='aluminum',feed_mm_min=feed,spindle_rpm=r.uniform(1000,4000,n),path_mm=path,duration_min=duration,energy_kwh=duration*power/60))
if __name__=='__main__':
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--csv'); g.add_argument('--smoke',action='store_true'); a=p.parse_args(); print(json.dumps({'source':'SYNTHETIC SMOKE TEST' if a.smoke else 'USER SUPPLIED CSV (provenance unverified)',**train(synthetic() if a.smoke else pd.read_csv(a.csv))},indent=2))
