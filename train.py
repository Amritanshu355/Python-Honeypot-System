"""Train offline on synthetic windows. Export exact scores on a bounded integer grid."""
from pathlib import Path
import json
import numpy as np
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score

rng=np.random.default_rng(355)
def typical(n):
    return np.column_stack([1+rng.poisson(4,n),rng.poisson(2,n)]).clip([1,0],[40,16])

model=IsolationForest(n_estimators=120,random_state=355,contamination=.025)
model.fit(typical(3000))
grid=np.array([(x,y) for x in range(1,41) for y in range(17)])
values=-model.score_samples(grid).reshape(40,17)
threshold=-model.offset_
# Evaluation includes overlap with the training distribution; no real incidents.
validation=np.vstack([typical(800),np.column_stack([rng.integers(7,29,200),rng.integers(1,14,200)])])
labels=np.arange(1000)>=800
pred=model.predict(validation)==-1
assert np.array_equal(pred,values[validation[:,0]-1,validation[:,1]]>threshold)
metrics={f.__name__:round(float(f(labels,pred)),4) for f in [precision_score,recall_score,f1_score]}
print(metrics)
data=dict(scores=values.round(8).tolist(),threshold=round(float(threshold),8),metrics=metrics,sklearn=sklearn.__version__)
Path(__file__).with_name('demo').joinpath('model.json').write_text(json.dumps(data,indent=1)+'\n')
