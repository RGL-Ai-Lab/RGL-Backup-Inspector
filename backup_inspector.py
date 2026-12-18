#!/usr/bin/env python3
"""Read-only correlation of Restic snapshot metadata with systemd execution evidence."""
import argparse, datetime as dt, json, math, re, subprocess
from pathlib import Path
UTC=dt.timezone.utc
HEX=re.compile(r"^[0-9a-f]{64}$")
PROPS=("LoadState","ActiveState","Result","ExecMainCode","ExecMainStatus","ExecMainStartTimestamp","ExecMainExitTimestamp","InvocationID")

def read_json(path):
    with open(path,"rb") as f:
        data=f.read(16*1024*1024+1)
    if len(data)>16*1024*1024: raise ValueError("JSON too large")
    return json.loads(data)

def epoch(s):
    if not isinstance(s,str): raise ValueError("Timestamp must be a string")
    if s.startswith("@"): n=float(s[1:])
    else:
        d=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
        if d.tzinfo is None: raise ValueError("Timestamp needs timezone")
        n=d.timestamp()
    if not math.isfinite(n) or n<=0: raise ValueError("Invalid timestamp")
    return n

def read_service(unit,user=False):
    if not re.fullmatch(r"[A-Za-z0-9_.@:-]+\.service",unit): raise ValueError("Expected service unit name")
    cmd=["systemctl"]+(["--user"] if user else [])+["show","--timestamp=unix",*[arg for p in PROPS for arg in ("-p",p)],unit]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=10,check=True)
    return dict(line.split("=",1) for line in r.stdout.splitlines() if "=" in line)

def result(status,reason,snapshot=None):
    out={"status":status,"reason":reason,"restore_tested":False}
    if snapshot: out.update(snapshot_id=snapshot["id"],snapshot_time=snapshot["time"])
    return out

def inspect(snapshots,service,host,tag,paths,now,max_age):
    if not isinstance(snapshots,list) or not isinstance(service,dict):
        return result("UNKNOWN","Invalid evidence structure.")
    if service.get("LoadState")!="loaded":
        return result("UNKNOWN","Service is not loaded.")
    state=service.get("ActiveState")
    if state in ("activating","active","deactivating","reloading"):
        return result("RUNNING","Service is active or transitioning; completion not established.")
    if state=="failed" or service.get("Result") not in (None,"","success") or service.get("ExecMainStatus") not in (None,"","0"):
        return result("FAILED","Latest service execution reports failure.")
    if state!="inactive" or service.get("Result")!="success" or service.get("ExecMainCode")!="1" or service.get("ExecMainStatus")!="0":
        return result("UNKNOWN","Normal process exit with status zero not established.")
    if not re.fullmatch(r"[0-9a-f]{32}",str(service.get("InvocationID",""))) or service["InvocationID"]=="0"*32:
        return result("UNKNOWN","Invocation identity absent.")
    try:
        start=epoch(service["ExecMainStartTimestamp"]);end=epoch(service["ExecMainExitTimestamp"])
        if start>end or end>now+5: raise ValueError()
    except (ValueError,TypeError,KeyError,OverflowError):
        return result("UNKNOWN","Invalid or missing execution timestamps.")
    candidates=[]
    for s in snapshots:
        if not isinstance(s,dict) or s.get("hostname")!=host: continue
        tags=s.get("tags"); covered=s.get("paths")
        if not isinstance(tags,list) or tag not in tags or not isinstance(covered,list) or not all(p in covered for p in paths):continue
        if not HEX.fullmatch(str(s.get("id",""))) or not HEX.fullmatch(str(s.get("tree",""))):continue
        try: t=epoch(s["time"])
        except (ValueError,TypeError,KeyError,OverflowError):continue
        candidates.append((t,s))
    if not candidates:return result("UNKNOWN","No matching snapshot metadata with required host, tag and paths.")
    t,s=max(candidates,key=lambda row:row[0])
    if not start-1<=t<=end+1:
        return result("MISMATCH","Latest matching snapshot is outside the latest successful service window.",s)
    if t>now+5:return result("UNKNOWN","Snapshot timestamp is in the future.",s)
    if now-t>max_age:return result("STALE","Correlated snapshot is older than the configured maximum age.",s)
    return result("CORRELATED","Snapshot metadata matches the latest normal service exit. No integrity or restore test was performed.",s)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshots",required=True,type=Path,help="File produced by restic snapshots --json")
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--service");g.add_argument("--service-json",type=Path,help="Previously captured systemd property mapping (caller trusted)")
    p.add_argument("--user",action="store_true",help="Query current user's systemd manager")
    p.add_argument("--host",required=True);p.add_argument("--tag",required=True);p.add_argument("--path",required=True,action="append",dest="paths")
    p.add_argument("--max-age-hours",type=float,default=30)
    a=p.parse_args()
    if not math.isfinite(a.max_age_hours) or not 0<a.max_age_hours<=8760:p.error("Invalid max age")
    try:
        service=read_json(a.service_json) if a.service_json else read_service(a.service,a.user)
        report=inspect(read_json(a.snapshots),service,a.host,a.tag,a.paths,dt.datetime.now(UTC).timestamp(),a.max_age_hours*3600)
    except (OSError,ValueError,subprocess.SubprocessError):
        report=result("UNKNOWN","Could not read required evidence.")
    print(json.dumps(report,indent=2))
    return {"CORRELATED":0,"FAILED":2,"STALE":2,"MISMATCH":2}.get(report["status"],3)

if __name__=="__main__": raise SystemExit(main())
