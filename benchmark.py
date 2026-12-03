"""Measure SELECT queries; include fetch time, exclude connection startup."""
import argparse, sqlite3, time, statistics, json
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('database'); p.add_argument('queries'); a=p.parse_args()
con=sqlite3.connect(Path(a.database).resolve().as_uri()+'?mode=ro',uri=True)
con.execute('PRAGMA foreign_keys=ON')
queries=[s.strip() for s in Path(a.queries).read_text().split(';') if s.strip()]
for i,q in enumerate(queries,1):
    plan=con.execute('EXPLAIN QUERY PLAN '+q).fetchall()
    expected=con.execute(q).fetchall(); times=[]
    for _ in range(30):
        start=time.perf_counter_ns(); result=con.execute(q).fetchall(); times.append((time.perf_counter_ns()-start)/1e6)
        assert result==expected
    print(json.dumps({'query':i,'rows':len(expected),'median_ms':statistics.median(times),'p95_ms':sorted(times)[28],'max_ms':max(times),'plan':plan}))
con.close()
