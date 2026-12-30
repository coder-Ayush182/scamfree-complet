from pathlib import Path
import json,sys
from urllib.parse import urlsplit
from zipfile import ZipFile,ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
files=['.gitignore','AUTH.md','scripts/package_deploy.py','backend/main.py','backend/requirements.txt','backend/Dockerfile','backend/.dockerignore','backend/.env.example','backend/train_models.py']
files += ['frontend/'+name for name in ['package.json','package-lock.json','index.html','tsconfig.json','tsconfig.node.json','postcss.config.js','tailwind.config.js','vite.config.ts','playwright.config.ts']]
for folder in ['frontend/public','frontend/src','frontend/tests','backend/app','backend/tests']:
    for path in (root/folder).rglob('*'):
        if path.is_file() and path.suffix in {'.py','.tsx','.ts','.js','.css','.svg','.png','.webmanifest'}:
            files.append(path.relative_to(root).as_posix())
origin=sys.argv[1].rstrip('/') if len(sys.argv)>1 else 'https://replace-with-your-backend.onrender.com'
url=urlsplit(origin)
if url.scheme!='https' or not url.hostname or url.netloc!=url.hostname or url.path or url.query or url.fragment:
    sys.exit('Pass the HTTPS backend origin only')
config={'framework':'vite','rewrites':[
    {'source':'/api/:path*','destination':origin+'/api/:path*'},
    {'source':'/health','destination':origin+'/health'},
    {'source':'/(.*)','destination':'/index.html'}]}
dest=root/'FraDec-deploy.zip'
with ZipFile(dest,'w',ZIP_DEFLATED) as z:
    for name in sorted(files):
        z.write(root/name,name)
    z.writestr('frontend/vercel.json',json.dumps(config,indent=2))
with ZipFile(dest) as z:
    assert z.testzip() is None
    assert not any(name.endswith(('.db','.env','.pem','.pyc')) or 'node_modules/' in name or '.git/' in name for name in z.namelist())
    print(len(z.namelist()),'files checked',dest)
if len(sys.argv)==1:
    print('Set both backend URLs in frontend/vercel.json before deploying to Vercel.')
