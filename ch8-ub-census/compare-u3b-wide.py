#!/usr/bin/env python3
"""Compare a wide U3B replay with the frozen VERIFIED/FAILED rows from U3."""
import argparse, csv, json
from collections import Counter
from pathlib import Path
import census
HERE=Path(__file__).resolve().parent
STATUSES=set(census.STATUS_ORDER)-{"NOT_RUN"}
RESOURCE={"TIMEOUT","OOM_CAP","OOM_GUARD","OOM_OTHER"}
def readcsv(p):
    with p.open(encoding="utf-8",newline="") as f: return list(csv.DictReader(f))
def compare(summary, artifacts):
    cfgs=census.load_configs(); req=census.load_json(HERE/"RUN-REQUEST.json")
    sub=req["run"]["census_subset"]
    baseline=readcsv(HERE/"u3b-wide-baseline.csv")
    failures=census.load_json(HERE/"u3b-wide-baseline-failures.json")["properties_by_harness"]
    old={r["harness"]:r for r in baseline}
    census.require(len(old)==139 and Counter(r["baseline_group"] for r in baseline)=={"VERIFIED":131,"FAILED":8},"baseline roster/count mismatch")
    census.require(set(old)==set(sub["affected"])|set(sub["anchors"]),"request roster differs from baseline")
    aggregate=census.load_json(summary/"aggregate.json")
    rows={}
    for r in readcsv(summary/"ub-census.csv"): rows.setdefault(r["harness"],[]).append(r)
    issues=[]
    if aggregate.get("cross_run_ok") is not True: issues.append("aggregate cross_run_ok is not true")
    if aggregate.get("coverage")!={"U3B":139} or set(rows)!=set(old): issues.append("aggregate coverage is not exactly the 139-row roster")
    results=[]; counts=Counter(); detailed=[]
    plan=census.subset_plan(sub,census.load_harnesses())
    for job in plan:
        inv=job["id"]; d=artifacts/("ub-census-"+inv)/inv
        try:
            census.require(not (d/"memguard.dead").exists(),"memguard exited early")
            kani=census.load_json(d/"kani.json"); pin=cfgs["kani"]["u3b"]
            census.require((kani.get("head"),kani.get("tree"),kani.get("dirty_tracked_files"))==(pin["commit"],pin["tree"],0),"wrong/dirty Kani identity")
            census.require(str(kani.get("cbmc")).split()[0:1]==["6.11.0"],"wrong CBMC version")
            std=census.load_json(d/"std.json")
            census.require(std.get("head")==cfgs["std"]["census_commit"] and std.get("tree")==cfgs["std"]["census_tree"],"wrong Std identity")
            exp=census.load_json(d/"export.json"); hs=exp.get("harnesses")
            census.require(exp.get("run_state")=="COMPLETE" and isinstance(hs,list),"incomplete/malformed export")
            names=[h["name"] for h in hs]
            census.require(len(names)==len(job["harnesses"]) and set(names)==set(job["harnesses"]),"export roster mismatch")
            checks={h["name"]:(h.get("failed_properties") or []) for h in hs}
        except (OSError,ValueError,TypeError,KeyError,AttributeError,census.CensusError) as e:
            issues.append(f"{inv}: {e}"); checks={}
        for name in job["harnesses"]:
            o=old[name]; entries=rows.get(name,[]); n=entries[0] if len(entries)==1 else {}; props=checks.get(name)
            valid=(n.get("identity_ok")=="true" and n.get("config")=="U3B" and n.get("invocation")==inv and n.get("kind")==o["kind"] and n.get("outcome") in STATUSES and n.get("result_source")=="EXPORT_JSON" and isinstance(props,list) and all(isinstance(p,dict) for p in props) and str(len(props))==n.get("n_failed"))
            if not valid:
                issues.append(f"{inv}: missing/inconsistent result for {name}"); n={}; props=[]; outcome="UNAVAILABLE"
            else: outcome=census.summary_bucket(n)
            prev=o["baseline_group"]; old_props=failures.get(name,[])
            def prop_sig(p): return (p.get("id",""),p.get("class",""),p.get("description",""),(p.get("file") or "").split("/library/")[-1]+":"+str(p.get("line") or "?"))
            old_sig=[prop_sig(p) for p in old_props]
            new_sig=[prop_sig(p) for p in props]
            if outcome=="UNAVAILABLE": disp="UNAVAILABLE"
            elif outcome in RESOURCE: disp="RESOURCE_CUTOFF"
            elif prev=="VERIFIED" and outcome=="FAILED": disp="NEW_FAILED"
            elif prev=="FAILED" and outcome=="FAILED": disp="FAILED_SIGNATURE_SAME" if old_sig==new_sig else "FAILED_SIGNATURE_CHANGED"
            elif outcome==prev: disp="VERDICT_SAME"
            else: disp="VERDICT_CHANGED"
            counts[(prev,disp,outcome)]+=1
            rec={"harness":name,"u3_outcome":prev,"u3b_outcome":outcome,"disposition":disp,"invocation":inv,
                 "u3_failed_id":o.get("failed_id",""),"u3_failed_class":o.get("failed_class",""),"u3_failed_description":o.get("failed_description",""),"u3_failed_location":o.get("failed_location",""),"u3_n_failed":o.get("n_failed",""),
                 "u3b_failed_id":n.get("failed_id",""),"u3b_failed_class":n.get("failed_class",""),"u3b_failed_description":n.get("failed_description",""),"u3b_failed_location":n.get("failed_location",""),"u3b_n_failed":n.get("n_failed",""),
                 "u3b_verification_time_s":n.get("verification_time_s",""),"u3b_cbmc_wall_s":n.get("cbmc_wall_s",""),"u3b_cbmc_peak_rss_kib":n.get("cbmc_peak_rss_kib",""),"u3b_rss_source":n.get("rss_source",""),"u3_failed_checks":json.dumps(old_props,ensure_ascii=False),"u3b_failed_checks":json.dumps(props,ensure_ascii=False)}
            results.append(rec)
            if disp in {"NEW_FAILED","FAILED_SIGNATURE_CHANGED"}: detailed.append({"harness":name,"disposition":disp,"invocation":inv,"checks":props})
    results.sort(key=lambda r:r["harness"])
    with (summary/"u3b-wide-coverage.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
    census.write_json(summary/"u3b-wide-new-or-changed-failures.json",detailed)
    lines=["# U3 → U3B wide replay","","Baseline: run 48103199984, 131 VERIFIED + 8 FAILED. `proof_credit=NONE`.","","| U3 baseline | Disposition | U3B outcome | Rows |","| --- | --- | --- | ---: |"]
    for (prev,disp,out),n in sorted(counts.items()): lines.append(f"| {prev} | {disp} | {out} | {n} |")
    lines += ["","## New or changed failures",""]
    lines += [f"- `{x['harness']}` ({x['disposition']}, {x['invocation']})" for x in detailed] or ["None among available rows."]
    if issues: lines += ["","## Incomplete comparison","",*[f"- {x}" for x in issues]]
    (summary/"U3B-WIDE-COVERAGE.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return int(bool(issues))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("summary",type=Path); p.add_argument("artifacts",type=Path); a=p.parse_args(); raise SystemExit(compare(a.summary,a.artifacts))
