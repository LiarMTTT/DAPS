"""Bind new, repair and keep decisions to a reviewed multi-atlas layout. Never edits pixels."""
from pathlib import Path
import argparse
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import texture_job as tj
from texture_job import read, sha, signature, require


def layout(folder):
    data = read(folder/'layout.json')
    stamp = sha(folder/'layout.json')
    report = read(folder/'report.json')
    require(data['schema']=='daps.uv.layout.1' and report['layout_sha256']==stamp and
            data['status']==report['status']=='needs_visual_review' and data['atlases'] and
            data['plan_sha256']==sha(folder/'plan.json'), 'layout incomplete, blocked or changed')
    faces = []
    for i,entry in enumerate(data['atlases'],1):
        require(entry['id']==f'{i:02d}' and entry['status']=='needs_visual_review' and
                not any(entry['blocking'].values()), 'unexpected atlas id or status')
        root=folder/entry['id']
        require(sha(root/'surface.npz')==entry['surface_sha256'], 'surface projection changed')
        require(sha(root/'template.json')==entry['template'], 'template changed')
        mapping=read(root/'mapping.json')
        require(mapping['base_token']==data['token'] and len(mapping['faces'])==entry['faces'],
                'mapping from another object')
        faces.extend(mapping['faces'])
    require(sorted(faces)==list(range(data['faces'])), 'unassigned or duplicate faces')
    return data,stamp


def draft(folder):
    data, stamp = layout(folder)
    entries = []
    for row in data['atlases']:
        snap = tj.inspect(folder/row['id'])
        old = row['original'] or {}
        entries.append(dict(id=row['id'], part=row['part'], size=snap['size'],
                            action='keep' if old.get('base') else 'new', template=snap['template'],
                            reference='', original='', mask='', result='', orm='', orm_origin='', brief='',
                            orientation='', seams='', exceptions={k:'' for k in snap['warnings']}))
    return dict(schema='daps.uv.brief.1', layout_sha256=stamp, atlases=entries)


def local(root,value):
    require(isinstance(value,str) and value.strip(), 'expected local file name')
    return (root/value).resolve()


def rel(path, directory):
    try:
        return os.path.relpath(path,directory)
    except ValueError:
        return str(path)


def verify_one(root, tab, entry, row, checking):
    action = entry['action']
    require(action in ('keep','new','repair'), 'use keep, new or repair')
    require(entry['id']==row['id'] and entry['part']==row['part'] and
            entry['template']==row['template'], 'atlas order, identity or template changed')
    t = tj.inspect(tab)
    require(t['size']==entry['size'], 'size changed')
    origin = row['original'] or {}
    old = None
    if action in ('keep','repair'):
        old = local(root,entry['original'])
        require(origin.get('base') and sha(old)==origin['base'],
                'original must be the image sampled by this source UV and mesh')
        tj.png(old,t['size'])
    else:
        require(not entry['original'], 'new painting cannot imply protection of an original')
    require(action=='repair' or not entry['mask'], 'repair requires an explicit action')
    fixed = dict(id=entry['id'], action=action, part=entry['part'], template=t['template'],
                 uv_sha256=t['uv'], atlas_size=t['size'], original_sha256=origin.get('base') if old else None)
    changed = None
    if action=='keep':
        require(not entry['result'], 'keep uses the unchanged original as its only result')
        result = old
    else:
        style = local(root,entry['reference'])
        mask = local(root,entry['mask']) if action=='repair' else None
        result=local(root,entry['result'])
        require(result.suffix.lower()=='.png' and result not in (old,style,mask),
                'use a different PNG for the candidate')
        review = dict(template=t['template'], layer=t['layer'], scope=t['scope'],
                      orientation=entry['orientation'],seams=entry['seams'],exceptions=entry['exceptions'])
        links = dict(reference=style,original=old,mask=mask)
        job = tj.prepare(tab,review=review,brief=entry['brief'],**links)
        fixed['paint_job']=job
        if checking:
            changed = tj.check(tab,job,result,**links)
            require(not changed['changed_pixels'] or changed['changed_pixels']['on_islands']>0,
                    'no change on the surface, check gutter-only repairs separately')
    orm = local(root,entry['orm']) if entry['orm'] else None
    require(orm is None or orm not in (result,old), 'ORM and color must be separate images')
    if action!='new' and origin.get('orm'):
        require(orm and sha(orm)==origin['orm'],'keep and repair must preserve the original ORM')
        fixed['original_orm_sha256']=origin['orm']
    elif orm:
        require(action=='new' and entry['orm_origin'].strip(),'new ORM needs its actual bake/material source')
    if not checking:
        return fixed, None
    require(result.is_file() and result.suffix.lower()=='.png', 'PNG missing')
    if orm:
        require(orm.suffix.lower()=='.png' and tj.png(orm,t['size']).mode=='RGB',
                'ORM must be a same-sized 8-bit RGB PNG')
        require(sha(orm)!=sha(result) and sha(orm) not in read(tab/'template.json')['maps'].values(),
                'incorrect or diagnostic ORM image')
    return fixed, dict(base=result, orm=orm, paint=changed)


def process(folder, recipe, out, job_path=None):
    data,stamp=layout(folder)
    spec=read(recipe)
    require(spec['schema']=='daps.uv.brief.1' and spec['layout_sha256']==stamp and
            len(spec['atlases'])==len(data['atlases']), 'wrong layout or incomplete brief')
    job=dict(schema='daps.uv.jobs.1', layout_sha256=stamp, recipe_sha256=sha(recipe), atlases=[])
    checking=job_path is not None
    if checking:
        previous=read(job_path)
        require(previous['recipe_sha256']==job['recipe_sha256'] and previous['layout_sha256']==stamp,
                'brief or layout changed after prepare')
    results=[]
    for entry,row in zip(spec['atlases'],data['atlases']):
        try:
            fixed,check=verify_one(recipe.parent,folder/row['id'],entry,row,checking)
        except (ValueError,KeyError,OSError,TypeError) as e:
            raise ValueError(f"atlas {row['id']} {row['part']}: {e}") from e
        job['atlases'].append(fixed)
        if checking:
            result={k:v for k,v in fixed.items() if k!='paint_job'}
            result['pixels']=check['paint']
            result['orm_origin']=entry['orm_origin']
            for k in ('base','orm'):
                file=check[k]
                result[k]=dict(file=rel(file,out.parent),sha256=sha(file)) if file else None
            if check['paint']:
                require(result['base']['sha256']==check['paint']['image_sha256'], 'candidate changed during check')
            results.append(result)
    job['job_id']=signature(job)
    if not checking:
        return job
    require(previous==job, 'different template, original, reference, mask or job')
    proof=dict(schema='daps.uv.checked.1', layout_sha256=stamp, job_id=job['job_id'],
               source_sha256=data['source_sha256'], atlases=results,
               status='needs_reprojection_and_review',signoff=None)
    proof['proof_id']=signature(proof)
    return proof


def main():
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest='action',required=True)
    for action in ('draft','prepare','check'):
        cmd=commands.add_parser(action)
        cmd.add_argument('folder',type=Path)
        cmd.add_argument('--out',type=Path,required=True)
        if action!='draft':
            cmd.add_argument('--recipe',type=Path,required=True)
        if action=='check':
            cmd.add_argument('--job',type=Path,required=True)
    args=p.parse_args()
    try:
        require(not args.out.exists(), 'output already exists')
        if args.action=='draft':
            data=draft(args.folder)
        else:
            data=process(args.folder,args.recipe.resolve(),args.out.resolve(),getattr(args,'job',None))
        with args.out.open('x',encoding='utf8') as stream:
            json.dump(data,stream,ensure_ascii=False,indent=2,allow_nan=False)
        print(args.action,len(data['atlases']),args.out)
    except (ValueError,KeyError,AttributeError,IndexError,OSError,ImportError,TypeError) as exc:
        p.error(str(exc))


if __name__=='__main__':
    main()
