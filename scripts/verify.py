import json,re,sys,pathlib,hashlib
root=pathlib.Path(__file__).resolve().parents[1]
lock=json.loads((root/'upstream-lock.json').read_text(encoding='utf-8'))
errors=[]
for t in lock['tools']:
    if not re.fullmatch(r'[0-9a-f]{40}',t['commit']): errors.append(t['repository']+': invalid SHA')
    if not t.get('license'): errors.append(t['repository']+': missing license')
for p in root.rglob('*'):
    if p.is_symlink(): errors.append('symlink: '+str(p.relative_to(root)))
    if p.name in {'.env','id_rsa','id_ed25519','auth.json'}: errors.append('sensitive filename: '+str(p.relative_to(root)))
print(json.dumps({'locked_tools':len(lock['tools']),'errors':errors,'status':'FAIL' if errors else 'PASS','scope':'static package checks only'},ensure_ascii=False,indent=2))
sys.exit(bool(errors))
