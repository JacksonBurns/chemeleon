import json
import sys

sys.path.insert(0, "scripts")
import wtl_final_table as t

for panel, order in (("A", t.DISPLAY_ORDER), ("B", t.TRAINED)):
    rows = t.score_panel(order, panel)
    print(f"--- panel {panel}: column credits vs pool denominators ---")
    for ds, den in (("biogen", 6), ("expansion", 9)):
        arms = ({k: v for k, v in t.MVC_ARMS.items()
                 if k not in t.TABPFN_ROWS} if panel == "B"
                else t.MVC_ARMS)
        c = t.mvc_counts(ds, arms)
        st = sum(v.get("ST", 0) for v in c.values())
        mt = sum(v.get("MT", 0) for v in c.values())
        print(f"  MVC {ds:9s} ST credits={st} (>= {den} endpoints, ties add) "
              f"MT credits={mt}")
    for m in order:
        s = sum(t.cell_num(rows[m][k]) for k in t.SUITES)
        parts = "+".join(str(t.cell_num(rows[m][k])) for k in t.SUITES)
        print(f"  {m:32s} {parts} = {s}  (table total {t.total(rows[m])})")
