"""Public integration API. Setup Manager calls check_configuration/configure only."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import uuid

from .email_service import (profile_dir, load_profile, setup_gui, render,
                            validate_settings, send_outlook, log_event)
from .email_validation import validate_attachments
from .variables import load_registry, validate_templates

@dataclass(frozen=True)
class EmailResult:
    status: str
    operation_id: str = ''
    detail: str = ''


def check_configuration(profile_id: str) -> bool:
    """Return True only when profile files exist and validate. No GUI or Outlook."""
    folder = profile_dir(profile_id)
    try:
        load_profile(folder)
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def configure(profile_id: str, project_name: str, *, variable_registry=None) -> bool:
    """Open locked profile editor. Returns whether profile is valid afterwards.

    Must be called from an interactive Windows desktop session.
    """
    if not isinstance(project_name, str) or not project_name.strip():
        raise ValueError('project_name is required.')
    folder = profile_dir(profile_id)
    registry = load_registry(variable_registry)
    setup_gui(folder, locked=True, project_name=project_name, registry=registry)
    return check_configuration(profile_id)


def send_email(profile_id: str, *, variables=None, attachments=(), dry_run=True,
               timeout=120, variable_registry=None, idempotency_key=None) -> EmailResult:
    """Send only when dry_run=False. Never retries an uncertain send.

    The consuming app must authorize recipients and decide when sending is allowed.
    """
    folder = profile_dir(profile_id)
    cfg, subject, body = load_profile(folder)
    values = {} if variables is None else variables
    if not isinstance(values, dict):
        raise ValueError('variables must be a dict.')
    registry = load_registry(variable_registry)
    validate_templates(subject, body, registry, values)
    html_body=None
    rich_file=folder/'body_rich.json'
    if rich_file.exists():
        from . import rich_text
        runs=rich_text.load(rich_file)
        if rich_text.plain(runs)!=body:
            raise ValueError('Rich/plain body mismatch. No email sent.')
        html_body=rich_text.render(runs,values,registry)
    subject, body = render(subject, values), render(body, values)
    validate_settings(cfg['sender'], cfg['to'], cfg['cc'], cfg['bcc'], subject, body)
    files = validate_attachments(list(attachments))
    operation_id = uuid.uuid4().hex
    unique_subject = subject
    event = {'timestamp':datetime.now().astimezone().isoformat(timespec='seconds'),
             'operation_id':operation_id,'profile':profile_id,
             'attachment_count':len(files),
             'status':'DRY_RUN' if dry_run else 'SUBMISSION_UNCERTAIN'}
    if dry_run:
        log_event(folder,event)
        return EmailResult('DRY_RUN',operation_id,'No email sent.')
    if idempotency_key is None:
        raise ValueError('idempotency_key required for real sends.')
    from .dedup import claim, finish
    previous = claim(folder,idempotency_key,operation_id)
    if previous:
        return EmailResult('DUPLICATE_BLOCKED',previous[0],f'Previous status: {previous[1]}')
    log_event(folder,event)
    try:
        status = send_outlook(cfg,unique_subject,body,files,max(2,min(int(timeout),600)),html_body=html_body,operation_id=operation_id)
        finish(folder,idempotency_key,status)
        event['status']=status
        log_event(folder,event)
        return EmailResult(status,operation_id)
    except Exception as exc:
        finish(folder,idempotency_key,'ERROR_UNCERTAIN')
        event['status']='ERROR_UNCERTAIN'
        event['error_type']=type(exc).__name__
        log_event(folder,event)
        return EmailResult('ERROR_UNCERTAIN',operation_id,str(exc))
