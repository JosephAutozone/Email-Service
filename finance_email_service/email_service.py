"""Reusable Outlook Classic email service. Python 3.11+, Windows, pywin32."""
import argparse
import json
import os
import re
import sys
import time
import uuid
from .email_validation import validate_recipients, validate_attachments
from datetime import datetime
from pathlib import Path

APP_NAME = 'FinanceEmailService'
CONFIG_NAME = 'email_config.json'
SUBJECT_NAME = 'subject.txt'
BODY_NAME = 'body.txt'
EMAIL_RE = re.compile(r'^[^\s@;,]+@[^\s@;,]+\.[^\s@;,]+$')


def profile_dir(profile):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', profile):
        raise ValueError('Profile must contain 1-64 letters, numbers, underscores or hyphens.')
    root = Path(os.environ.get('LOCALAPPDATA') or Path.home() / '.config')
    return root / APP_NAME / 'profiles' / profile


def parse_addresses(text):
    return list(dict.fromkeys(s.strip() for s in re.split(r'[;,\n]+', text) if s.strip()))


def validate_addresses(addresses, field):
    if any(not EMAIL_RE.fullmatch(addr) for addr in addresses):
        raise ValueError(f'Invalid email address in {field}.')


def validate_settings(sender, to, cc, bcc, subject, body):
    validate_recipients(sender.strip(), to, cc, bcc)
    if not subject.strip() or not body.strip():
        raise ValueError('Subject and message body cannot be empty.')
    if '\n' in subject or '\r' in subject:
        raise ValueError('Subject must be one line.')


def atomic_write(path, content):
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(content)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def setup_gui(folder, locked=False, project_name=None, registry=None):
    from .profile_gui import open_manager
    return open_manager(folder, profile_dir, validate_settings, atomic_write, locked=locked, project_name=project_name, registry=registry)


def load_profile(folder):
    cfg = json.loads((folder / CONFIG_NAME).read_text(encoding='utf-8'))
    if cfg.get('schema_version') != 1:
        raise ValueError('Unsupported profile schema version.')
    subject = (folder / SUBJECT_NAME).read_text(encoding='utf-8').strip()
    body = (folder / BODY_NAME).read_text(encoding='utf-8')
    sender = cfg['sender'].strip()
    to, cc, bcc = [cfg[key] for key in ('to', 'cc', 'bcc')]
    if not all(isinstance(x, list) and all(isinstance(v, str) for v in x) for x in (to, cc, bcc)):
        raise ValueError('Invalid recipient lists in profile.')
    validate_settings(sender, to, cc, bcc, subject, body)
    return cfg, subject, body


def render(template, values):
    # Only simple {variable} placeholders; fail closed on missing values.
    def replace(match):
        key = match.group(1)
        if key not in values:
            raise ValueError(f'Missing template variable: {key}')
        return str(values[key])
    return re.sub(r'\{([A-Za-z_][A-Za-z0-9_]*)\}', replace, template)


def log_event(folder, event):
    path = folder / 'email_log.jsonl'
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(event, ensure_ascii=False) + '\n')


def send_outlook(cfg, subject, body, attachments, timeout, html_body=None, operation_id=None):
    import win32com.client as win32
    outlook = win32.Dispatch('Outlook.Application')
    session = outlook.GetNamespace('MAPI')
    account = next((acc for acc in session.Accounts
                    if str(acc.SmtpAddress).lower() == cfg['sender'].lower()), None)
    if account is None:
        raise RuntimeError('Configured sender account was not found in Outlook Classic.')
    sent_folder = account.DeliveryStore.GetDefaultFolder(5)
    mail = outlook.CreateItem(0)
    mail.SendUsingAccount = account
    mail.DeleteAfterSubmit = False
    mail.To = '; '.join(cfg['to'])
    mail.CC = '; '.join(cfg['cc'])
    mail.BCC = '; '.join(cfg['bcc'])
    mail.Subject = subject
    # Hidden MAPI named property. Some Outlook/Exchange configurations may not
    # preserve it on the Sent copy; in that case return NOT_VERIFIED, never guess.
    property_name = 'http://schemas.microsoft.com/mapi/string/{7CDA6DB4-4F3A-4DBA-AB51-7F7839B708B1}/FinanceAutomationOperationId'
    if operation_id is None:
        raise ValueError('operation_id is required for correlation.')
    mail.PropertyAccessor.SetProperty(property_name, operation_id)
    mail.Body = body
    if html_body is not None:
        mail.HTMLBody = html_body
    for path in attachments:
        mail.Attachments.Add(str(path))
    mail.Save()
    # After Send(), errors or timeouts do not prove non-delivery.
    mail.Send()
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            items = sent_folder.Items
            items.Sort('[SentOn]', True)
            for index, item in enumerate(items):
                if index >= 200:
                    break
                try:
                    if str(item.PropertyAccessor.GetProperty(property_name)) == operation_id:
                        return 'FOUND_IN_SENT'
                except Exception:
                    continue
        except Exception:
            pass
        time.sleep(2)
    return 'NOT_VERIFIED'


def main():
    parser = argparse.ArgumentParser(description='Reusable Outlook Classic email service')
    parser.add_argument('--profile', default='default')
    parser.add_argument('--project', help='Path to project_manifest.json; locks profile to project')
    parser.add_argument('--setup', action='store_true', help='Configure project profile; never sends')
    parser.add_argument('--check', action='store_true', help='Check project profile without GUI or sending')
    parser.add_argument('--configure', action='store_true', help='Open the profile editor')
    parser.add_argument('--manage', action='store_true', help='Manage profiles without sending')
    parser.add_argument('--send', action='store_true', help='Actually send via Outlook Classic')
    parser.add_argument('--idempotency-key', help='Stable unique key for a business email operation; required with --send')
    parser.add_argument('--attachment', action='append', default=[], help='File to attach (repeatable)')
    parser.add_argument('--vars', help='JSON file containing template variable values')
    parser.add_argument('--variables-registry', help='Developer-owned JSON registry for template variables')
    parser.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    project_name = None
    locked = False
    selected_profile = args.profile
    if args.project:
        from .manifest_adapter import read_manifest
        manifest, selected_profile = read_manifest(args.project)
        project_name = manifest['project_name']
        locked = True
    elif args.setup or args.check:
        parser.error('--setup and --check require --project')
    folder = profile_dir(selected_profile)
    required = (CONFIG_NAME, SUBJECT_NAME, BODY_NAME)
    if args.check:
        from .manifest_adapter import profile_ready
        ready = profile_ready(folder, load_profile)
        print(f'{project_name}: ' + ('READY' if ready else 'SETUP_REQUIRED'))
        return 0 if ready else 5
    if args.setup:
        from .variables import load_registry
        registry = load_registry(args.variables_registry)
        setup_gui(folder, locked=True, project_name=project_name, registry=registry)
        from .manifest_adapter import profile_ready
        ready = profile_ready(folder, load_profile)
        print('READY' if ready else 'SETUP_REQUIRED')
        return 0 if ready else 5
    if locked and not args.configure and not args.manage:
        from .manifest_adapter import profile_ready
        if not profile_ready(folder, load_profile):
            print('SETUP_REQUIRED: Run --project <manifest> --setup before sending.', file=sys.stderr)
            return 5
    if args.configure or args.manage or not all((folder / n).is_file() for n in required):
        from .variables import load_registry
        registry = load_registry(args.variables_registry)
        if not setup_gui(folder, locked=locked, project_name=project_name, registry=registry):
            print('Profile setup was cancelled or incomplete; no email sent.', file=sys.stderr)
            return 2
        print(f'Profile saved: {folder}. No email sent during setup.')
        return 0
    cfg, subject, body = load_profile(folder)
    values = {}
    if args.vars:
        values = json.loads(Path(args.vars).read_text(encoding='utf-8'))
        if not isinstance(values, dict):
            raise ValueError('--vars must contain a JSON object.')
    from .variables import load_registry, validate_templates
    validate_templates(subject, body, load_registry(args.variables_registry), values)
    html_body = None
    rich_file=folder/'body_rich.json'
    if rich_file.exists():
        from . import rich_text
        runs=rich_text.load(rich_file)
        if rich_text.plain(runs)!=body:
            raise ValueError('Rich/plain body mismatch. No email sent.')
        html_body=rich_text.render(runs,values,load_registry(args.variables_registry))
    subject, body = render(subject, values), render(body, values)
    validate_settings(cfg['sender'], cfg['to'], cfg['cc'], cfg['bcc'], subject, body)
    attachments = validate_attachments(args.attachment)
    operation_id = uuid.uuid4().hex
    unique_subject = subject
    event = {'timestamp': datetime.now().astimezone().isoformat(timespec='seconds'),
             'operation_id': operation_id, 'profile': args.profile,
             'status': 'DRY_RUN' if not args.send else 'SUBMISSION_UNCERTAIN',
             'attachment_count': len(attachments)}
    if not args.send:
        print('DRY RUN: No email sent.')
        print('Sender:', cfg['sender'], '| To:', ', '.join(cfg['to']))
        print('CC:', ', '.join(cfg['cc']), '| BCC count:', len(cfg['bcc']))
        print('Subject:', unique_subject)
        print('Attachments:', ', '.join(map(str, attachments)) or '(none)')
        log_event(folder, event)
        return 0
    # Claim a stable key before attempting Outlook, preventing repeated sends.
    if not args.idempotency_key:
        raise ValueError('--send requires --idempotency-key to prevent duplicate requests.')
    from .dedup import claim, finish
    previous = claim(folder, args.idempotency_key, operation_id)
    if previous:
        print(f'DUPLICATE_BLOCKED: previous operation={previous[0]} status={previous[1]}')
        return 6
    log_event(folder, event)
    try:
        status = send_outlook(cfg, unique_subject, body, attachments, max(2, min(args.timeout, 600)), html_body=html_body, operation_id=operation_id)
        finish(folder, args.idempotency_key, status)
        event['status'] = status
        log_event(folder, event)
        print(f'{status}: {operation_id}')
        return 0 if status == 'FOUND_IN_SENT' else 3
    except Exception as exc:
        finish(folder, args.idempotency_key, 'ERROR_UNCERTAIN')
        event['status'] = 'ERROR_UNCERTAIN'
        event['error_type'] = type(exc).__name__
        log_event(folder, event)
        print(f'ERROR_UNCERTAIN: {exc}. Do not automatically resend.', file=sys.stderr)
        return 4


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
