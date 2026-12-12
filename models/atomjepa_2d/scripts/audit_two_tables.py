import json
import sys

sys.path.insert(0, "scripts")
import wtl_final_table as t

for panel, order in (("A", t.DISPLAY_ORDER), ("B", t.TRAINED)):
    rows = t.score_panel(order)
    print(f"--- panel {panel} ({len(order)} rows, self-contained pool) ---")
    for ds, den in (("biogen", 6), ("expansion", 9)):
        arms = {k: v for k, v in t.MVC_ARMS.items() if k in order}
        c = t.mvc_counts(ds, arms)
        st = sum(v.get("ST", 0) for v in c.values())
        mt = sum(v.get("MT", 0) for v in c.values())
        print(f"  MVC {ds:9s} ST credits {st} over {den} endpoints "
              f"({st - den} tie-credits) | MT {mt} ({mt - den} tie-credits)")
    for m in order:
        tv = t.totals_split(rows[m])
        parts = [t.cell_num(rows[m][k]) for k in t.SUITES]
        assert sum(parts) == tv["ST"] + tv["MT"], (panel, m)
        print(f"  {m:30s} {'+'.join(map(str, parts))} = "
              f"{sum(parts)} = ST/MT {tv['ST']}/{tv['MT']}")
print("ALL ROW TOTALS = SUM OF CELLS (asserted)")
