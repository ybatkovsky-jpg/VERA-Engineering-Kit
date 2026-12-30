import shutil,subprocess,json
out={}
for name in ['git','python','node','docker','codex']:
    exe=shutil.which(name)
    if not exe: out[name]={'status':'missing'}; continue
    try:
        p=subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=15)
        out[name]={'exit':p.returncode,'version':p.stdout.strip()[:300]}
    except (OSError,subprocess.TimeoutExpired): out[name]={'status':'unavailable'}
print(json.dumps(out,indent=2))
