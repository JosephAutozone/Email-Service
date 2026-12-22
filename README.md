# Finance Email Service V1.4

Standalone Python library, **not Setup Manager**. Public integration API: `check_configuration(profile_id)`, `configure(profile_id, project_name)`, `send_email(profile_id, variables=..., attachments=..., dry_run=True)`.

## Architecture
- `finance_email_service/api.py`: supported public API for applications and future Setup Manager.
- `finance_email_service/email_service.py`: legacy Outlook COM engine and CLI.
- `finance_email_service/profile_gui.py`: profile editor; in project mode profile selector is locked.
- `finance_email_service/email_validation.py`: preflight validation.
- `finance_email_service/manifest_adapter.py`: compatibility adapter for the V1.3 `--project` CLI. **Future Setup Manager owns manifests**, not Email Service.
- `email_service.py`: backwards-compatible CLI entrypoint.

## Install / tests
From this folder, run `py -3.11 -m pip install -r requirements.txt` and `py -3.11 -m unittest discover -s tests -v`.

## CLI compatibility (V1.3)
- `py -3.11 email_service.py --project path\to\project_manifest.json --check`
- `py -3.11 email_service.py --project path\to\project_manifest.json --setup`
- `py -3.11 email_service.py --profile prueba_correo` (DRY RUN)
- `py -3.11 email_service.py --profile prueba_correo --send --attachment "C:\test\sample.xlsx"` (REAL SEND)

## Integration example (Python)
Import `from finance_email_service import check_configuration, configure, send_email`. The application chooses a fixed profile ID, checks it, invokes `configure` only in interactive setup, and uses `send_email(..., dry_run=False)` only after explicit business authorization. Do not silently retry `NOT_VERIFIED` or `ERROR_UNCERTAIN`.

Profiles remain at `%LOCALAPPDATA%\FinanceEmailService\profiles\<profile_id>` and V1.2/V1.3 configurations are compatible. No migration or deletion is performed.

## Scope and limitations
- Dependency installation, project manifests, installer packaging and cross-module orchestration belong to the future **Setup Manager repository**.
- Email Service handles profiles, templates, validation, Outlook COM and logs.
- This release has no HTML editor, variable registry, concurrent-send locking or guaranteed exactly-once delivery.
- `FOUND_IN_SENT` is not proof of recipient delivery. Windows GUI and Outlook sending must be validated on your machine.
- Profiles use per-file atomic writes, not an atomic multi-file transaction.
