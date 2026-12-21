"""Read the talk's explicit recorded log edition, without running its producers."""
import hashlib
import json
from pathlib import Path
import re

EDITION = 'spinor-talk-recorded-20yr-pv-v1'
PINS = {
    'traces_20.log': '484cef52550cbd631259b72a51f4fb7fe249c960cf54faa07c4dc0f7100c3ef1',
    'traces_20.json': '0a9e1cf636305f04c110c545c141b623a45253fd77541c299ded7ee904b26271',
    'decomp.log': '83378fe43e2ef0eeede4d35e3998dad7aa0967d835ec8e9d05bb11546f87ac2f',
}
TRACE_CASES = (
    ('Llama-1B', 'Model_Size/LLM_H100_8GPU_Node_Lamma1B_SeqLength2048_Deepspeedds_z3_BatchSize16.csv'),
    ('Llama-3B', 'Model_Size/LLM_H100_8GPU_Node_Lamma3B_SeqLength2048_Deepspeedds_z3_BatchSize16.csv'),
    ('Llama-8B z3', 'Model_Size/LLM_H100_8GPU_Node_Lamma8B_SeqLength2048_Deepspeedds_z3_BatchSize16.csv'),
    ('Llama-8B z2', 'DeepSpeed_parallel_sitting/LLM_H100_8GPU_Node_Lamma8B_SeqLength2048_Deepspeedds_z2_BatchSize16.csv'),
)
NUMBER = r'-?\d+(?:\.\d+)?'
TRACE = re.compile(rf'(none|rack)\s+(\S+)\s+E\s+({NUMBER})\s+P\s+({NUMBER})\s+SMES mf0/1/3 ({NUMBER})/({NUMBER})/({NUMBER})\s+SC k1/1.5/2 ({NUMBER})/({NUMBER})/({NUMBER})')


def trace_rows(log, identities):
    """The producer's ordered Pool.map binds truncated log names to full identities.

    JSON supplies names/rack/E/P only. Its later cost values are not this log edition.
    """
    metadata = json.loads(identities)
    if metadata['years'] != 20 or metadata['scale'] != 'sync':
        raise ValueError('Talk traces require the recorded 20-year synchronous edition')
    logged = []
    for line in log.splitlines():
        match = TRACE.fullmatch(line)
        if match:
            logged.append(match.groups())
        elif not re.fullmatch(r'\d+ s', line):
            raise ValueError('Malformed recorded trace log row')
    source = metadata['rows']
    if len(logged) != len(source) or not logged:
        raise ValueError('Recorded trace log and full identity count differ')
    bound = {}; seen = set()
    for row, fields in zip(source, logged):
        mode, shortened, energy, power, *costs = fields
        identity = (row['name'], row['rack'])
        if identity in seen:
            raise ValueError('Ambiguous duplicate full trace identity')
        seen.add(identity)
        if (type(row['rack']) is not bool or mode != ('rack' if row['rack'] else 'none') or
            shortened != Path(row['name']).stem[:60] or
            energy != f"{row['E_MJ']:.1f}" or power != f"{row['P_MW']:.1f}"):
            raise ValueError('Recorded log order or trace identity does not match its metadata')
        bound[identity] = list(map(float, costs))
    result = []
    for label, suffix in TRACE_CASES:
        matches = [values for (name, rack), values in bound.items() if not rack and name.endswith('/' + suffix)]
        if len(matches) != 1:
            raise ValueError(f'Recorded talk trace must have exactly one none-mode identity: {label}')
        costs = matches[0]
        result.append((label, costs[0], costs[1], costs[4]))
    return result


def decomposition(log):
    lines = log.splitlines()
    if len(lines) != 3 or not re.fullmatch(r'MULT 1\.560 annuity 12\.46', lines[0]):
        raise ValueError('Talk decomposition requires the recorded 20-year 5% PV accounting header')
    sm = re.fullmatch(rf'SMES\s+capex ({NUMBER}) \(magnet ({NUMBER}) pcs ({NUMBER}) controls ({NUMBER}) cryocooler ({NUMBER})\)\s+opex PV ({NUMBER}) \({NUMBER}/yr; cryo {NUMBER} kW, conv loss {NUMBER} kW\)\s+pcs repl ({NUMBER})\s+salvage ({NUMBER})\s+TCO ({NUMBER})', lines[1])
    sc = re.fullmatch(rf'SC\s+capex ({NUMBER}) \(bank ({NUMBER}) thermal ({NUMBER}) pcs ({NUMBER})\)\s+opex PV ({NUMBER}) \({NUMBER}/yr\)\s+repl ({NUMBER})\s+salvage ({NUMBER})\s+TCO ({NUMBER})\s+life {NUMBER} X {NUMBER}', lines[2])
    if sm is None or sc is None:
        raise ValueError('Malformed or ambiguous recorded decomposition rows')
    cap, magnet, pcs, controls, cryo, op, repl, salvage, total = map(float, sm.groups())
    if abs(cap - sum((magnet, pcs, controls, cryo))) > .025:
        raise ValueError('SMES rounded capex components do not reconcile')
    sm_parts = [magnet, pcs, round(controls + cryo, 2), op, repl, salvage]
    sm_total = total
    cap, bank, thermal, pcs, op, repl, salvage, total = map(float, sc.groups())
    # The log prints bank + thermal + PCS; the remaining capex is the controls line.
    controls = round(cap - bank - thermal - pcs, 2)
    sc_parts = [round(bank + thermal, 2), pcs, controls, op, repl, salvage]
    for name, parts, cost in (('SMES', sm_parts, sm_total), ('SC', sc_parts, total)):
        if min(parts[:-1]) < 0 or parts[-1] > 0 or abs(sum(parts) - cost) > .035:
            raise ValueError(f'{name} rounded decomposition does not reconcile to its TCO')
    return sm_parts, sc_parts, sm_total, total


def load_recorded_costs(economics):
    data = {}
    for name, expected in PINS.items():
        raw = (Path(economics) / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'Stale or mixed talk cost edition: {name}; select a reviewed edition, do not substitute current costs')
        data[name] = raw
    rows = trace_rows(data['traces_20.log'].decode(), data['traces_20.json'].decode())
    sm, sc, sm_total, sc_total = decomposition(data['decomp.log'].decode())
    provenance = {'schema': 1, 'edition': EDITION, 'qualification': 'recorded-log-consistency-only',
                  'inputs': dict(PINS), 'units': 'million USD, recorded 20-year PV costs',
                  'identityBinding': 'Ordered producer log rows match full JSON identities, rack mode and rounded E/P; JSON costs are not consumed.'}
    return rows, sm, sc, sm_total, sc_total, provenance
