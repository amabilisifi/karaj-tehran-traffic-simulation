from experiments.grid_search import coarse_grid,fine_grid,summarize,rank

def test_grids():
    assert len(set(coarse_grid()))==280
    f=fine_grid([(80,300,1),(120,1000,2.5)])
    assert len(f)==16 and all(80<=v<=120 and 300<=w<=1000 and 1<=h<=2.5 for v,w,h in f)

def test_feasibility_and_ranking():
    rows=[dict(speed=v,warning=600,headway=1.5,accidents_per_hour=a,mean_delay_all_s=d) for v,a,d in [(80,1,5),(90,3,1),(100,0,2)] for _ in range(20)]
    s=summarize(rows)
    assert [r['status'] for r in s]==['supported','infeasible','uncertain']
    assert [r['speed'] for r in rank(s)]==[100,80]
