"""Inspect saved HumanIK wiring in a Maya ASCII scene. No host, MEL, plugins or references."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


TYPES = ('joint', 'HIKCharacterNode', 'HIKControlSetNode', 'hikIKEffector', 'hikFKJoint',
         'HIKFK2State', 'HIKEffector2State', 'HIKPinning2State', 'HIKSolverNode', 'HIKState2SK')
MARKS = {'code': re.compile(rb'[;/{}"\x60]'), 'quote': re.compile(rb'["\\]'),
         'cmd': re.compile(rb'[\x60\\]'), 'line': re.compile(rb'[\r\n]'),
         'block': re.compile(rb'\*/')}
NODE = re.compile(rb'^createNode\s+(\w+)\s+(?:(?:-s|-ss|-shared|-skipSelect)\s+)*'
                  rb'-(?:n|name)\s+"([^"\\\r\n]+)"(?=\s|$)')
LINK = re.compile(rb'^(connectAttr|disconnectAttr)\s+(?:(?:-f|-force|-na|-nextAvailable)\s+)*'
                  rb'"([^"\\\r\n]+)"\s+"([^"\\\r\n]+)"'
                  rb'(?:\s+(?:-na|-nextAvailable|-(?:l|lock)\s+(?:on|off|yes|no|0|1)))?$')
MAX_STATEMENT = 16384
MAX_RECORDS = 1000000


def statements(stream, stats):
    """Stream top-level records. Ignore string bodies as code, comments and procedure bodies."""
    state, depth, tail = 'code', 0, b''
    record = bytearray()
    header = stream.readline(256).removeprefix(b'\xef\xbb\xbf')
    if not header.startswith(b'//Maya ASCII ') or b'\0' in header or not header.endswith(b'\n'):
        raise ValueError('Expected a Maya ASCII header')

    def keep(piece):
        if not depth and len(record) <= MAX_STATEMENT:
            if not record:
                piece = piece.lstrip()
            record.extend(piece[:MAX_STATEMENT + 1 - len(record)])

    while True:
        chunk = stream.read(65536)
        if b'\0' in chunk:
            raise ValueError('Binary data in .ma file')
        data = tail + chunk
        pos, end = 0, len(data) - int(bool(chunk))
        while pos < end:
            hit = MARKS[state].search(data, pos)
            k = min(hit.start(), end) if hit else end
            if state in ('code', 'quote'):
                keep(data[pos:k])
            pos = k
            if pos == end:
                break
            ch, pair = data[pos:pos+1], data[pos:pos+2]
            pos += 1
            if state in ('quote', 'cmd'):
                if state == 'quote':
                    keep(pair if ch == b'\\' else ch)
                if ch == b'\\':
                    pos += 1
                else:
                    state = 'code'
            elif state in ('line', 'block'):
                pos += int(state == 'block')
                state = 'code'
            elif pair in (b'//', b'/*'):
                keep(b' ')
                state = 'line' if pair == b'//' else 'block'
                pos += 1
            elif ch == b'"':
                state = 'quote'
                keep(ch)
            elif ch == b'\x60':
                state = 'cmd'
                keep(b' ? ')
                stats['command_substitutions_ignored'] += 1
            elif ch == b'{':
                record.clear()
                depth += 1
            elif ch == b'}':
                if not depth:
                    raise ValueError('Unbalanced block')
                depth -= 1
                record.clear()
            elif ch == b';' and not depth:
                command = bytes(record).strip()
                if len(record) > MAX_STATEMENT:
                    stats['oversize_statements_ignored'] += 1
                    if command.startswith((b'createNode', b'connectAttr', b'disconnectAttr')):
                        stats['unsupported_records'] += 1
                elif command:
                    yield command
                record.clear()
            else:
                keep(ch)
        if not chunk:
            break
        tail = data[pos:]
    if state not in ('code', 'line') or depth or record.strip():
        raise ValueError('Incomplete Maya ASCII statement, string or block')


def scan(stream):
    stats, counts, names, links = Counter(), Counter(), {}, set()
    destinations = defaultdict(set)
    for cmd in statements(stream, stats):
        word = cmd.split(None, 1)[0]
        if word == b'createNode':
            m = NODE.match(cmd)
            if not m:
                stats['unsupported_records'] += 1
                continue
            kind, name = m[1].decode('ascii'), m[2]
            if kind in TYPES:
                counts[kind] += 1
            stats['named_declarations'] += 1
            if name in names:
                names[name] = None  # never collapse ambiguous short names
            else:
                names[name] = kind
        elif word in (b'connectAttr', b'disconnectAttr'):
            m = LINK.fullmatch(cmd)
            if not m or not all(b'.' in plug for plug in (m[2], m[3])):
                stats['unsupported_records'] += 1
                continue
            edge = (m[2], m[3])
            if word == b'connectAttr':
                stats['connect_records'] += 1
                if re.match(rb'connectAttr\s+-(?:f|force)\s', cmd):
                    links.difference_update(destinations[m[3]])
                    destinations[m[3]].clear()
                links.add(edge)
                destinations[m[3]].add(edge)
            else:
                stats['disconnect_records'] += 1
                links.discard(edge)
                if m[3] in destinations:
                    destinations[m[3]].discard(edge)
        elif word == b'file':
            stats['file_commands_ignored'] += 1
        elif word == b'delete' or (word == b'rename' and not re.match(rb'rename\s+-uid\s', cmd)):
            stats['scene_edits_ignored'] += 1
        if len(names) + len(links) > MAX_RECORDS:
            raise ValueError('Record limit exceeded')
    stats['ambiguous_names'] = sum(k is None for k in names.values())
    graph = defaultdict(set)
    for left, right in links:
        a, x = left.split(b'.', 1)
        b, y = right.split(b'.', 1)
        if not names.get(a) or not names.get(b):
            stats['unresolved_links'] += 1
            continue
        if names[a] in TYPES and names[b] in TYPES:
            graph[a, names[b]].add((x, b, y))
            graph[b, '<'+names[a]].add((y, a, x))
    rows = [trace(graph, k) for k, v in names.items() if v == 'HIKSolverNode']
    return dict(schema='daps.hik-ascii/1', scope='saved_declarations_and_connections_only',
                evaluated=False, unmodeled_edits=bool(stats['scene_edits_ignored']), nodes={k: counts[k] for k in TYPES}, scan=dict(sorted(stats.items())),
                solvers=rows, solvers_with_both_input_paths_and_output=sum(r['linked_example'] for r in rows))


def trace(graph, solver):
    """Use the same solver, character, control set and slot. Never join by file totals."""
    def targets(src, kind, x, y):
        return {b for a, b, d in graph.get((src, kind), ()) if a == x and d == y}

    def inputs(src, kind, x=b'InputCharacterState', y=b'OutputCharacterState'):
        return targets(src, '<'+kind, x, y)

    characters = inputs(solver, 'HIKCharacterNode', b'InputCharacterDefinition', b'OutputCharacterDefinition')
    states = targets(solver, 'HIKState2SK', b'OutputCharacterState', b'InputCharacterState')
    fk_states = inputs(solver, 'HIKFK2State')
    pin_states = inputs(solver, 'HIKPinning2State', b'InputEffectorState', b'OutputEffectorState')
    eff_states = {e for p in pin_states for e in inputs(p, 'HIKEffector2State', b'InputEffectorState', b'EFF')}
    sets, outputs, joints = set(), set(), set()
    seen = defaultdict(set)
    complete = False
    for char in characters:
        belongs = targets(char, 'HIKControlSetNode', b'OutputCharacterDefinition', b'HIC')
        sets.update(belongs)
        slots = {(j, slot) for slot, j, a in graph.get((char, '<joint'), ()) if a == b'ch'}
        joints.update(slots)
        out = set()
        out_slots = set()
        adapters = fk_states & targets(char, 'HIKFK2State', b'OutputCharacterDefinition', b'InputCharacterDefinition')
        for sk in states & targets(char, 'HIKState2SK', b'OutputCharacterDefinition', b'InputCharacterDefinition'):
            for x, j, y in graph.get((sk, 'joint'), ()):
                if re.fullmatch(rb'[trs][xyz]', y) and x.endswith(y.capitalize()) and (j, x[:-2]) in slots:
                    out.add((j, y))
                    out_slots.add(x[:-2])
        outputs.update(out)
        for controls in belongs:
            local = defaultdict(set)
            for slot, node, port in graph.get((controls, '<hikFKJoint'), ()):
                if port == b'ch' and slot in out_slots and any(
                        b in adapters and x in (b'wm', b'wm[0]') and y == slot+b'GX'
                        for x, b, y in graph.get((node, 'HIKFK2State'), ())):
                    local['fk'].add(node)
            for slot, node, port in graph.get((controls, '<hikIKEffector'), ()):
                if port != b'ch':
                    continue
                stem, bracket, index = slot.partition(b'[')
                for x, e, y in graph.get((node, 'HIKEffector2State'), ()):
                    if e not in eff_states or x not in (b'wm', b'wm[0]') or y != stem+b'GX'+bracket+index:
                        continue
                    local['ik'].add(node)
                    for key, src, attr in (('reach_t', b'rt', b'ReachT'), ('reach_r', b'rr', b'ReachR')):
                        if e in targets(node, 'HIKEffector2State', src, stem+attr+bracket+index):
                            local[key].add(node)
                    pins = pin_states & targets(e, 'HIKPinning2State', b'EFF', b'InputEffectorState')
                    for key, src, attr in (('pin_t', b'pint', b'PinT'), ('pin_r', b'pinr', b'PinR')):
                        if pins & targets(node, 'HIKPinning2State', src, stem+attr):
                            local[key].add(node)
            complete |= bool(local['fk'] and local['ik'] and out)
            for key, ids in local.items():
                seen[key].update(ids)
    return dict(characters=len(characters), control_sets=len(sets), state_to_skeleton=len(states),
                skeleton_slots=len(joints), inputs={key: len(seen[key]) for key in
                ('ik', 'fk', 'reach_t', 'reach_r', 'pin_t', 'pin_r')},
                output_joints=len({j for j, attr in outputs}), output_channels=len(outputs),
                linked_example=complete)


def inspect(path):
    path = Path(path)
    if path.suffix.lower() != '.ma' or not path.is_file():
        raise ValueError('Provide a local Maya ASCII .ma file')
    with path.open('rb') as stream:
        return scan(stream)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('--out', type=Path, help='Create a new JSON file. Default is stdout.')
    args = ap.parse_args()
    try:
        result = json.dumps(inspect(args.source), indent=2) + '\n'
        if args.out:
            if args.out.suffix.lower() != '.json':
                raise ValueError('Output must end with .json')
            with args.out.open('x', encoding='utf8') as dest:
                dest.write(result)
        else:
            sys.stdout.write(result)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))


if __name__ == '__main__':
    main()
