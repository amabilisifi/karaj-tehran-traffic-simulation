from experiments.scenarios import design,demand_for,run_one,summarize

def test_design():
    d=design(); assert len({s.name for s in d})==len(d)
    b=demand_for(d[0]); s=d[1]; c=demand_for(s)
    assert c['entrances'][s.ramp]['min_vph']==b['entrances'][s.ramp]['min_vph']*s.factor
    assert all(c['entrances'][k]==b['entrances'][k] for k in b['entrances'] if k!=s.ramp)

def test_run_and_pair():
    b=design()[0]; r=run_one((b,42,10/3600,0,.5)); assert r['generated']==r['active']+r['queued']+r['exited']; assert summarize([r])[0]['mean_delay_all_s_paired_delta_mean']==0
