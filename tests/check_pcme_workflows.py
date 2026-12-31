"""Offline DAPS task/stage contract. A configured SDK enables extra plan checks, never a live request."""
import argparse
from io import StringIO
import json
import os
from pathlib import Path
import sys
from unittest.mock import Mock, patch


def check_actors(bus, pcme):
    """Exercise the CLI through SDK construction without contacting a running host."""
    for actor in (None, 'codex', 'claude', 'agy', 'dsh', 'desktop', 'test', 'unknown'):
        args = ['bus.py', 'pcme']
        if actor is not None:
            args.extend(['--actor', actor])
        args.extend(['regions', '--revision', 'example'])
        sdk = Mock()
        sdk.Client.return_value.observe.return_value = dict(found=0, items=[])
        with patch.object(pcme, 'sdk', return_value=(sdk, None)), patch.object(sys, 'argv', args), \
                patch.object(sys, 'stdout', StringIO()), patch.object(sys, 'stderr', StringIO()):
            if actor == 'unknown':
                try:
                    bus.main()
                except SystemExit as exc:
                    assert exc.code == 2 and '--actor' in sys.stderr.getvalue()
                else:
                    raise AssertionError('unknown PCME actor accepted')
                sdk.Client.assert_not_called()
            else:
                bus.main()
                sdk.Client.assert_called_once_with(actor=actor or 'codex')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills',type=Path,default=Path(__file__).resolve().parents[1]/'skills')
    root = parser.parse_args().skills.resolve(strict=True)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root/'daps/scripts'))
    import bus
    import daps_pcme as pcme
    check_actors(bus, pcme)
    stages = bus.library.route_map()['tasks']
    assert set(stages) == set(bus.OWNERS)
    assert pcme.EDITS == {task:bus.OWNERS[task] for task in pcme.WRITE_STAGES}
    assert set(pcme.RECHECK) == set(pcme.EDITS)
    assert set(pcme.RECHECK.values()) <= pcme.READS - {'pick'}
    assert set(pcme.EVIDENCE)==pcme.READS and not set(pcme.PAIRS).intersection(pcme.INSPECTIONS)
    assert all(key in stages and stage in stages[key] for key,stage in pcme.REVIEW)
    summary = pcme.workflows(bus.OWNERS,stages,bus.skill_version)
    assert summary['tasks']==len(stages) and not summary['procedures']
    assert summary['access']==dict(read_only=16,candidate_only=10,selection_only=1,specialist_only=26)
    assert not summary['live_requests'] and summary['signoff'] is None
    installed = summary['host']['installed']
    native_stages, writable, combinations = 0, 0, 0
    for task, owner in bus.OWNERS.items():
        native = task in pcme.READS or task in pcme.EDITS
        for stage in stages[task] or (None,):
            combinations += 1
            spec = pcme.procedure(task,stage)
            plan = bus.plan(task,stage=stage,available=('pcme','relay','research','workbench','omni'))
            assert not plan['live_requests'] and plan['signoff'] is None
            assert plan['execution']=='plan_only' and (plan.get('host')=='pcme')==native
            if not native:
                assert spec['access']=='specialist_only'
                continue
            native_stages += 1
            assert plan['native']['stage']==stage and not plan['native']['automatic_fallback']
            assert all(s['owner'] in ('PCME','DAPS','Artist') for s in plan['steps'])
            write = task in pcme.EDITS and (task,stage) not in pcme.REVIEW
            assert write == (spec['access']=='candidate_only')
            assert write == pcme.can_edit(task,stage)
            if write:
                writable += 1
            assert (spec['access']=='selection_only') == (task=='pick')
            ops = {s['operation']:s for s in plan['steps']}
            for action in ('pcme_trial','pcme_commit','pcme_replay'):
                assert (action in ops)==(installed and write), (task,stage,action)
            if not installed:
                assert plan['state']=='unavailable'
                continue
            assert plan['native']['access']==spec['access']
            assert ('pcme_select' in ops)==(write or task=='pick')
            if write:
                assert '--stage '+stage in ops['pcme_trial']['interface']
                assert ops['pcme_replay']['recheck']==pcme.RECHECK[task]
            if task in pcme.RIG_TASKS and write:
                assert 'pcme_rig' in ops and '--rig-steps' in ops['pcme_trial']['interface']
                assert ops['pcme_trial']['rig']['all_original_chains']
            if installed and (pcme.location()/'lib/sculpt_tools.py').is_file():
                extra=ops.get('pcme_trial',{}).get('sculpt')
                assert bool(extra)==(write and task=='topology-trial')
                if extra:
                    assert extra['require']=='pcme.sculpt/1' and extra['writeback']=='modifier_apply'
                    assert '--stage '+stage in extra['layer_preview'] and extra['layer_and_writeback_separate']
            if spec['inspection']:
                command = ops['pcme_geometry']['interface']
                assert '--inspect '+spec['inspection'] in command
                assert ('--candidate' in command) == spec['pair'] == ('--source' in command)
            for flag, expected in [('busy','reread_before_write'),('annotation','reselect')]:
                denied=bus.plan(task,stage=stage,available=('pcme','relay'),**{flag:True})
                assert denied['state']==expected and denied['native']['access']=='read_only'
                assert all(s['operation'] not in ('pcme_trial','pcme_commit','pcme_select') for s in denied['steps'])
        if native:
            for lang in ('','.en'):
                text=(root/owner/('SKILL'+lang+'.md')).read_text(encoding='utf8')
                assert 'pcme workflows' in text and 'references/pcme.md' in text and task in text,(owner,task,lang)
    assert pcme.can_edit('ta','P10') and not pcme.can_edit('ta','P06') and not pcme.can_edit('ta','P09')
    assert not pcme.can_edit('ta-check','P10') and not pcme.can_edit('ta-check','P14')
    assert pcme.can_edit('unwrap','P09') and pcme.can_edit('paint','P10')
    assert not pcme.can_edit('unwrap','P10') and not pcme.can_edit('paint','P09')
    assert pcme.procedure('model','P12')['inspection']=='key-compare'
    assert pcme.can_edit('topology-trial','P08') and not pcme.can_edit('topology-trial','P12')
    try:
        pcme.Adapter.sculpt_layer(None,'stale',stage='P12',steps=[])
    except ValueError as ex:
        assert '可写阶段' in str(ex)
    else:
        raise AssertionError('P12 只能复核形态键，不得改写雕刻层')
    assert pcme.procedure('model','P14')['inspection']=='material-readback'
    assert pcme.procedure('topology-trial','P14')['inspection']=='topology-check'
    assert pcme.can_edit('rig','P11') and pcme.can_edit('controls','P11') and pcme.can_edit('animate','P13')
    assert not pcme.can_edit('rig','P12') and not pcme.can_edit('animate','P12')
    assert not pcme.can_edit('model','P00') and not pcme.can_edit('rig-check','P11')
    assert not pcme.can_edit('mesh','P12') and not pcme.can_edit('model','P15')
    with patch.dict(os.environ, {'DAPS_PCME_ROOT':str(root/'not-a-local-engine')}):
        plan=bus.plan('mesh',available=('pcme','relay'))
        assert plan['state']=='unavailable' and plan['host']=='pcme'
        assert not any(s['operation'] in ('capture_intent','pcme_commit') for s in plan['steps'])
    legacy=bus.plan('mesh',live=True,surface=True,available=('relay','research','workbench'))
    assert 'host' not in legacy and {'capture_intent','read_preview','sample_surface'} <= {v['operation'] for v in legacy['steps']}
    assert bus.plan('base-fit')['state']=='needs_fit_target'
    assert 'pcme_sdk' not in sys.modules and 'bpy' not in sys.modules
    print(json.dumps(dict(tasks=len(stages), combinations=combinations, native_stages=native_stages,
                          candidate_stages=writable, installed=installed, live_requests=0)))


if __name__=='__main__':
    main()
