"""Bounded transport projection; the durable material result remains complete."""
import copy
import hashlib
import json
from pathlib import Path

# Reserve room for the SDK's pretty formatting inside its unchanged 16 MiB bound.
DELIVERY_BUDGET = 15 * 1024 * 1024


def envelope_size(record):
    fields = {k: record[k] for k in ('success', 'operation_id', 'stage', 'error_code', 'error')}
    for key in ('changes', 'compile', 'save', 'validation', 'retry', 'data'):
        fields[key + '_json'] = json.dumps(record[key], ensure_ascii=False, sort_keys=True)
    return len(json.dumps(fields, ensure_ascii=False, sort_keys=True).encode('utf-8'))


def project_for_delivery(record, journal_path):
    """Only redundant raw JSON is omitted; small results are returned unchanged."""
    original_size = envelope_size(record)
    if original_size <= DELIVERY_BUDGET:
        return record
    data = record['data']
    first = data.get('native_raw_result')
    second = data.get('native_result', {}).get('_raw_native_json')
    if not isinstance(first, str) or first != second or 'transport_projection' in data:
        raise ValueError('Oversized result does not have the admitted duplicate raw JSON fields')
    path = Path(journal_path).resolve()
    raw = path.read_bytes()
    journal = json.loads(raw)
    if journal.get('operation_id') != record['operation_id'] or journal.get('result') != record:
        raise ValueError('Durable result differs from the sealed delivery result')
    projected = copy.deepcopy(record)
    projected['data']['native_raw_result'] = None
    projected['data']['native_result']['_raw_native_json'] = None
    projected['data']['transport_projection'] = {
        'kind': 'duplicate_raw_json_externalized',
        'full_result_journal': str(path),
        'journal_sha256': hashlib.sha256(raw).hexdigest(),
        'journal_bytes': len(raw),
        'full_result_pointer': '/result',
        'omitted_json_pointers': ['/data/native_raw_result', '/data/native_result/_raw_native_json'],
        'original_envelope_utf8_bytes': original_size,
        'typed_outcomes_and_parsed_observations_preserved': True,
        'original_journal_unchanged': True,
    }
    if envelope_size(projected) > DELIVERY_BUDGET:
        raise ValueError('Projected material result still exceeds the bounded delivery budget')
    return projected
