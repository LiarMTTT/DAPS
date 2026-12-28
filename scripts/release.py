"""Check this DAPS source tree and create both ZIPs in a new local directory on request."""
from __future__ import annotations
import argparse
import ast
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT/'skills'
ADDON = 'daps-mesh-repair/scripts/daps_mesh_highlight/'
PARTS = {'__init__.py','analyze.py','corrections.py','display.py'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def tree():
    entries = (ROOT/'scripts/release-files.txt').read_text(encoding='utf8').splitlines()
    require(entries == sorted(set(entries)) and len({x.casefold() for x in entries})==len(entries),
            'unordered or duplicate release file')
    paths = {}
    for name in entries:
        p = PurePosixPath(name)
        require(not p.is_absolute() and str(p)==name and '\\' not in name and ':' not in name and
                not any(x.startswith('.') for x in p.parts) and len(p.parts)>=2, 'invalid path '+name)
        f = SKILLS/p
        require(f.is_file() and f.resolve(strict=True)==f, 'missing or linked file '+name)
        b = f.read_bytes()
        text = b.decode('utf8')
        require('\x00' not in text and '\r' not in text, 'use UTF-8 with LF '+name)
        if name.endswith('.py'):
            compile(text,name,'exec')
        if name.endswith('.json'):
            json.loads(text)
        paths[name] = b
    license_text = (ROOT/'LICENSE.md').read_bytes()
    require(license_text.strip() and paths.get('daps/LICENSE.md') == license_text,
            'include an exact copy of LICENSE.md in the daps Skill')
    return paths


def metadata(files):
    names = {n.split('/')[0] for n in files}
    versions = {}
    for name in sorted(names):
        header = files[name+'/SKILL.md'].decode('utf8').split('---')[1]
        number = re.search(r'(?m)^  version: "(\d+\.\d+\.\d+)"$',header)
        require(number and re.search(r'(?m)^name: '+re.escape(name)+'$',header), 'bad metadata '+name)
        require(name=='daps' or re.search(r'(?m)^  parent: daps$',header),'unknown Skill owner '+name)
        versions[name] = number[1]
    source = ast.parse(files[ADDON+'__init__.py'].decode('utf8'))
    info = [ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign)
            and any(isinstance(x,ast.Name) and x.id=='bl_info' for x in n.targets)]
    require(len(info)==1,'missing bl_info')
    ver=info[0]['version']
    require(len(ver)==3 and all(type(i) is int and i>=0 for i in ver),'bad add-on version')
    return versions,'.'.join(map(str,ver))


def archive(parts):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as out:
        for name,b in sorted(parts.items()):
            entry=zipfile.ZipInfo(name)
            entry.create_system=3
            entry.external_attr=0o100644<<16
            out.writestr(entry,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(buf) as z:
        require(z.testzip() is None and z.namelist()==sorted(parts),'bad archive members')
        for name,data in parts.items():
            require(z.read(name)==data,'changed during compression '+name)
    return buf.getvalue()


def cli(*args):
    run=subprocess.run([sys.executable,'-I','-B','-X','utf8',SKILLS/'daps/scripts/bus.py',*args],
                       cwd=ROOT,capture_output=True,encoding='utf8',timeout=60,check=True)
    return json.loads(run.stdout)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,help='New output folder outside this repository. Omit for in-memory checks.')
    args=parser.parse_args()
    files=tree()
    versions,plugin=metadata(files)
    inventory=cli('list')
    require(versions=={'daps':inventory['version'],**{x['skill']:x['version'] for x in inventory['children']}},
            'version mismatch')
    checks=cli('kb-check')
    require(checks['integrity']=='verified' and checks['methods']['skills']==len(versions),'invalid guide')
    included={k[len(ADDON):] for k in files if k.startswith(ADDON)}
    require(included==PARTS,'review the add-on manifest')
    addon={'daps_mesh_highlight/'+part:files[ADDON+part] for part in PARTS}
    bundles={f'DAPS-{versions["daps"]}.zip':files, f'DAPS-Mesh-Highlight-{plugin}.zip':addon}
    output={}
    report={'versions':versions,'methods':checks['methods'],'archives':[]}
    for name,parts in bundles.items():
        data=archive(parts)
        sha=hashlib.sha256(data).hexdigest()
        output[name]=data
        output[name+'.sha256']=(sha+'  '+name+'\n').encode('ascii')
        report['archives'].append(dict(name=name,files=len(parts),bytes=len(data),sha256=sha))
    if args.out:
        target=Path(os.path.abspath(args.out))
        require(target==args.out.resolve() and not target.is_relative_to(ROOT) and not target.exists()
                and target.parent.is_dir(),'choose a new unlinked sibling output folder')
        target.mkdir(exist_ok=False)
        for name,data in output.items():
            with (target/name).open('xb') as f:
                f.write(data)
    print(json.dumps(report,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
