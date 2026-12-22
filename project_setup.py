"""Project manifest loading and profile readiness checks. No package installation."""
import json
import re
from pathlib import Path

ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')

def read_manifest(path):
    path = Path(path).expanduser().resolve(strict=True)
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict) or obj.get('schema_version') != 1:
        raise ValueError('Unsupported project manifest schema_version (expected 1).')
    for field in ('project_id', 'project_name'):
        if not isinstance(obj.get(field), str) or not obj[field].strip():
            raise ValueError(f'Missing project field: {field}')
    if not ID.fullmatch(obj['project_id']):
        raise ValueError('Invalid project_id.')
    email = obj.get('email')
    if not isinstance(email, dict) or email.get('enabled') is not True:
        raise ValueError('This version requires email.enabled=true.')
    profile = email.get('profile', obj['project_id'])
    if not isinstance(profile, str) or not ID.fullmatch(profile):
        raise ValueError('Invalid email profile.')
    # Require same identifier to prevent accidentally sharing another project's profile.
    if profile != obj['project_id']:
        raise ValueError('email.profile must equal project_id in V1.3.')
    return obj, profile

def profile_ready(folder, load_profile):
    try:
        load_profile(folder)
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False
