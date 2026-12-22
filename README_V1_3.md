# Email Service V1.3: Project-aware setup

**Requirements:** Windows, Python 3.11, Outlook Classic and pywin32. V1.3 does **not** install dependencies; that belongs to the future Setup Manager.

## Test without touching your existing `prueba_correo` profile

1. Extract ZIP into a new directory and open it in VS Code.
2. `py -3.11 -m pip install -r requirements.txt`
3. `py -3.11 -m unittest -v test_validation.py test_project_setup.py`
4. `py -3.11 email_service.py --project project_manifest.example.json --check` (expected SETUP_REQUIRED / exit code 5 if no vcb_report profile)
5. `py -3.11 email_service.py --project project_manifest.example.json --setup` (opens the editor, locks the profile, does **not** send)
6. `py -3.11 email_service.py --project project_manifest.example.json --check` (expected READY)
7. `py -3.11 email_service.py --project project_manifest.example.json` (DRY RUN, no email)

The developer ships a manifest with each application, with a unique `project_id` and user-facing `project_name`. The user never types the profile ID. The setup UI has no profile selector in project mode. Existing V1.2 profiles remain in `%LOCALAPPDATA%\FinanceEmailService\profiles\<project_id>` and are not migrated or deleted.

For integration, the app should call `--check` before running and open `--setup` only in interactive mode when required. In unattended mode, stop and log `SETUP_REQUIRED`; do not launch GUI. `--send` remains explicitly required for actual sending. Use `--manage` without `--project` for the legacy multi-profile administrator.

**Limitations:** If an already-valid profile exists, closing Setup without saving leaves it valid; the return status is readiness, not evidence that a new save occurred. The manifest is developer-controlled, not cryptographically authenticated. Profile writes are atomic per file, not transactional across all three files. There is no durable duplicate-send prevention yet. Test the Tkinter GUI and Outlook integration on Windows before production.
