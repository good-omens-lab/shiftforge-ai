"""Paired stress tests of fixed plans on fresh synthetic draws."""
import json
import numpy as np
from unified import prepare
from uncertainty import replay


def stress():
    d, e, _, nominal, risk, _, _ = prepare()
    draws = np.random.default_rng(2029).random((500, *d.shape))
    for probability in (0, .1, .25, .4):
        for name, plan in (("nominal", nominal), ("risk", risk)):
            outcomes = np.array([replay(plan, d + (u < probability), e) for u in draws])
            yield dict(overrun_probability=probability, plan=name, scenarios=len(draws),
                       mean_inr=outcomes[:, 2].mean(), mean_total_delay=outcomes[:, 1].mean(),
                       p95_total_delay=np.quantile(outcomes[:, 1], .95, method="higher"),
                       on_time_fraction=(outcomes[:, 1] == 0).mean())


if __name__ == "__main__":
    print(json.dumps(list(stress()), indent=2))
