import re
from pathlib import Path

EMAIL = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
EXTENSIONS = {'.xlsx', '.xlsm', '.xls', '.csv', '.pdf', '.txt', '.docx', '.pptx', '.zip'}

def validate_recipients(sender, to, cc, bcc):
    if not isinstance(sender, str) or len(sender) > 254 or not EMAIL.fullmatch(sender):
        raise ValueError('Invalid sender email.')
    if not to:
        raise ValueError('At least one To recipient is required.')
    seen = set()
    for label, group in [('To', to), ('CC', cc), ('BCC', bcc)]:
        if not isinstance(group, list):
            raise ValueError(f'{label} must be a list.')
        for address in group:
            if not isinstance(address, str) or len(address) > 254 or not EMAIL.fullmatch(address):
                raise ValueError(f'Invalid {label} address: {address!r}')
            if address.casefold() in seen:
                raise ValueError(f'Duplicate recipient: {address}')
            seen.add(address.casefold())
    if len(seen) > 50:
        raise ValueError('Maximum 50 recipients.')

def validate_attachments(paths):
    if len(paths) > 10:
        raise ValueError('Maximum 10 attachments.')
    result, seen, total = [], set(), 0
    for raw in paths:
        path = Path(raw).expanduser().resolve(strict=True)
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            raise ValueError(f'Invalid attachment type or path: {path}')
        if str(path).casefold() in seen:
            raise ValueError(f'Duplicate attachment: {path}')
        seen.add(str(path).casefold())
        size = path.stat().st_size
        if not 0 < size <= 20 * 1024 * 1024:
            raise ValueError(f'Attachment empty or over 20 MiB: {path}')
        total += size
        if total > 25 * 1024 * 1024:
            raise ValueError('Attachments exceed 25 MiB total.')
        with path.open('rb') as stream:
            stream.read(1)
        result.append(path)
    return result
