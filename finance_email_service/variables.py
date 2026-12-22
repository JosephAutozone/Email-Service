"""Developer-owned variable registry and safe text template validation."""
import json
import re
from pathlib import Path

TOKEN = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')
NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

def load_registry(source):
    """Read versioned registry JSON or mapping; never evaluate templates as code."""
    if source is None:
        return None
    data = json.loads(Path(source).read_text(encoding='utf-8')) if isinstance(source, (str, Path)) else source
    if not isinstance(data, dict) or data.get('schema_version') != 1 or not isinstance(data.get('variables'), list):
        raise ValueError('Invalid variable registry (schema_version=1 required).')
    result = {}
    for entry in data['variables']:
        if not isinstance(entry, dict):
            raise ValueError('Invalid registry entry.')
        name, description, example = entry.get('name'), entry.get('description'), entry.get('example')
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in result:
            raise ValueError(f'Invalid or duplicate variable name: {name!r}')
        if not isinstance(description, str) or not description.strip() or not isinstance(example, str):
            raise ValueError(f'Variable {name} needs description and example strings.')
        result[name] = {'description':description, 'example':example}
    return result

def validate_templates(subject, body, registry, values=None):
    """Reject unknown placeholders; optionally require runtime values for used tokens."""
    used = set(TOKEN.findall(subject + '\n' + body))
    if registry is not None:
        unknown = used - set(registry)
        if unknown:
            raise ValueError('Unknown template variables: ' + ', '.join(sorted(unknown)))
    if values is not None:
        missing = used - set(values)
        if missing:
            raise ValueError('Missing runtime variables: ' + ', '.join(sorted(missing)))
    return used
