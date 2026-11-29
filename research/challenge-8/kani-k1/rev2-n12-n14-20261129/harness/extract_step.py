import sys, yaml
wf = yaml.safe_load(open(sys.argv[1]))
for step in wf["jobs"]["ubuntu"]["steps"]:
    if step.get("id") == "pins":
        sys.stdout.write(step["run"])
        print(f"# timeout-minutes={step['timeout-minutes']} wd={step['working-directory']}", file=sys.stderr)
        break
else:
    raise SystemExit("no pins step")
