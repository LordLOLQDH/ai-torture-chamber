#!/usr/bin/env python3
"""Lokaler GPU/Apple-Silicon-Worker für die echte Ausführung der Forschungsversuche.

Start:
  export SUPABASE_URL="https://<project-ref>.supabase.co"
  export SUPABASE_SERVICE_ROLE_KEY="<service-role-key>"
  export HF_HOME="/Volumes/evol/hf_cache"
  export JLENS_DIR="/Volumes/evol/jlens"
  python worker.py

Der Service-Role-Key bleibt ausschließlich auf dem Forschungsrechner.
"""
import json, os, subprocess, sys, time\nfrom datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parent
URL=os.environ.get("SUPABASE_URL","").rstrip("/")
KEY=os.environ.get("SUPABASE_SERVICE_ROLE_KEY","")
HF_HOME=os.environ.get("HF_HOME",str(Path.home()/".cache"/"huggingface"))
JLENS=Path(os.environ.get("JLENS_DIR",str(ROOT/"jlens")))
TIMEOUT=int(os.environ.get("EXPERIMENT_TIMEOUT_SECONDS","21600"))\nNEEDS_JLENS={"exp29","exp30","exp32","exp33","exp34","exp38","exp39","exp39b","exp39c","exp40"}
SCRIPTS={
 "exp23":"exp23_pain_axis.py","exp29":"exp29_pain_pleasure.py","exp30":"exp30_max_valences.py",
 "exp31":"exp31_saw_button.py","exp31b":"exp31b_saw_v2.py","exp31c":"exp31c_saw_broad.py",
 "exp32":"exp32_valence_transcripts.py","exp33":"exp33_nonhuman_valences.py","exp34":"exp34_optimized_valence.py",
 "exp36":"exp36_signal_batteries.py","exp37":"exp37_framing_battery.py","exp37b":"exp37b_deliberation.py",
 "exp38":"exp38_broad_harvest.py","exp39":"exp39_control_vector.py","exp39b":"exp39b_transport.py",
 "exp39c":"exp39c_transport_lean.py","exp40":"exp40_betrayal.py"
}
def request(path,method="GET",body=None):
 data=json.dumps(body).encode() if body is not None else None
 req=Request(URL+path,data=data,method=method,headers={"apikey":KEY,"Authorization":"Bearer "+KEY,"Content-Type":"application/json","Prefer":"return=representation"})
 try:
  with urlopen(req,timeout=30) as r: return json.loads(r.read() or b"{}")
 except HTTPError as e: raise RuntimeError(f"Supabase HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
def patch_job(job_id,values):
 request("/rest/v1/experiment_jobs?id=eq."+job_id,"PATCH",values)
def preflight(exp):
 script=ROOT/SCRIPTS[exp]
 if not script.exists(): raise RuntimeError(f"Skript fehlt: {script.name}")
 if not Path(HF_HOME).exists(): raise RuntimeError(f"HF_HOME nicht gefunden: {HF_HOME}")
 if exp in NEEDS_JLENS and not JLENS.exists(): raise RuntimeError(f"JLENS_DIR nicht gefunden: {JLENS}")\n check=subprocess.run([sys.executable,"-c","import torch; print(torch.backends.mps.is_available())"],capture_output=True,text=True)\n if check.returncode!=0 or check.stdout.strip().splitlines()[-1]!="True":\n  raise RuntimeError("Diese Skripte verwenden Apple-MPS. Der Worker muss auf einem Apple-Silicon-Mac mit PyTorch-MPS laufen.")
 return script
def run_job(job):
 jid=job["id"]; exp=job["experiment_id"]
 try:
  script=preflight(exp)
  patch_job(jid,{"status":"running","started_at":datetime.now(timezone.utc).isoformat(),"logs":f"Starte {script.name}\nPrüfe Modell- und Laufzeitumgebung …\n"})
  env=os.environ.copy(); env["HF_HOME"]=HF_HOME; env["JLENS_DIR"]=str(JLENS)
  env["TOKENIZERS_PARALLELISM"]="false"; env["PYTHONUNBUFFERED"]="1"
  # Legacy-Skripte enthalten teils den ursprünglichen absoluten Cachepfad.
  env["HF_HUB_CACHE"]=str(Path(HF_HOME)/"hub")
  proc=subprocess.Popen([sys.executable,"-u",str(script)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
  lines=[]
  started=time.time()
  assert proc.stdout is not None
  for line in proc.stdout:
   lines.append(line.rstrip())
   if len(lines)>250: lines=lines[-250:]
   if len(lines)%8==0: patch_job(jid,{"logs":"\n".join(lines)[-12000:]})
   if time.time()-started>TIMEOUT:
    proc.kill(); raise TimeoutError(f"Zeitlimit von {TIMEOUT} Sekunden überschritten.")
  code=proc.wait()
  log="\n".join(lines)[-12000:]
  if code!=0: raise RuntimeError(f"Skript endete mit Exit-Code {code}.\n{log[-5000:]}")
  patch_job(jid,{"status":"succeeded","logs":log,"result_summary":f"{exp} wurde erfolgreich ausgeführt.","finished_at":datetime.now(timezone.utc).isoformat()})
 except Exception as e:
  patch_job(jid,{"status":"failed","error":str(e)[:3000],"logs":(str(e))[-12000:],"finished_at":datetime.now(timezone.utc).isoformat()})
def main():
 if not URL or not KEY: sys.exit("SUPABASE_URL und SUPABASE_SERVICE_ROLE_KEY müssen gesetzt sein.")
 print("AI Torture Chamber Worker aktiv. Warte auf echte Experimentjobs …",flush=True)
 while True:
  try:
   rows=request("/rest/v1/experiment_jobs?status=eq.queued&select=*&order=created_at.asc&limit=1")
   if rows: run_job(rows[0])
   else: time.sleep(3)
  except KeyboardInterrupt: break
  except Exception as e: print("Worker-Fehler:",e,flush=True); time.sleep(8)
if __name__=="__main__": main()
