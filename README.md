# Finance Email Service

**Version:** v1.7.1-rc1  
**Status:** Candidate for supervised integration; not yet approved for unattended execution or general deployment.  
**Environment:** Windows, Python 3.11, and Outlook Classic configured with the sending account.

Reusable Python module for configuring and sending emails from Finance automations. Each project can have its own profile, and users can configure recipients and messages through a graphical interface without manually editing code, JSON, or templates.

**Important:** `FOUND_IN_SENT` means the message was found in Sent Items; it **does not** confirm delivery to the recipient. The module does not automatically retry ambiguous sends.

## Features

- Independent profiles per project and Windows user.
- Tkinter interface for sender, To, CC, BCC, subject, and message.
- Dynamic variables declared by each automation, with a catalog and insertion through the interface.
- Message editor supporting **bold**, *italic*, and underline formatting.
- Safe HTML generation for Outlook while preserving plain-text compatibility.
- Single or multiple attachments with preventive validation.
- **DRY RUN** mode by default; actual sending requires explicit authorization.
- Outlook Classic account selection by SMTP address.
- Message correlation in Sent Items using an internal MAPI property, without adding `[Ref:...]` to the subject.
- Operation logging and persistent duplicate-request blocking using SQLite.
- Public API for integration with Setup Manager, VCB List Report, and other automations.

## Repository Structure

```text
Email-Service/
├── finance_email_service/
│   ├── __init__.py
│   ├── api.py                 # Public API
│   ├── email_service.py       # Outlook COM engine and CLI
│   ├── email_validation.py    # Recipients and attachments
│   ├── profile_gui.py         # Graphical configuration
│   ├── variables.py           # Variable registry
│   ├── rich_text.py           # Persistence and safe HTML
│   ├── dedup.py               # SQLite duplicate protection
│   └── manifest_adapter.py   # Compatibility with V1.3 CLI
├── tests/
├── email_service.py           # CLI entry point
├── variables.example.json
├── requirements.txt
└── README.md
```


## Development Requirements and Installation

- Install Python 3.11 on Windows.
- Install **Outlook Classic** and ensure the sending account is added and available. **New Outlook** does not replace the COM interface used here.
- Open the repository folder in VS Code or PowerShell.
- Install dependencies:

```powershell
py -3.11 -m pip install -r requirements.txt
```

The main dependency is `pywin32`. SQLite (`sqlite3`) and Tkinter are part of the standard Python installation when included in the distribution being used.

In the future, **Setup Manager** will prepare each project's environment and dependencies. This library does not install packages by itself.

## Profile Configuration

Profiles are stored outside the repository, per user:

```text
%LOCALAPPDATA%\FinanceEmailService\profiles\<profile_id>\
```

Main files:

| File | Purpose |
|---|---|
| `email_config.json` | Sender, To, CC, and BCC |
| `subject.txt` | Subject template |
| `body.txt` | Plain-text version |
| `body_rich.json` | Rich-message content and styles, if present |
| `email_log.jsonl` | Operation log |
| `send_guard.sqlite3` | Idempotency keys and attempt states |

Do not manually edit or delete SQLite files or production profiles to force resending.

### Open the Editor

```powershell
py -3.11 email_service.py --profile prueba_correo --configure
```

To test the variable catalog:

```powershell
py -3.11 email_service.py --profile prueba_variables --configure --variables-registry variables.example.json
```

To manage existing profiles:

```powershell
py -3.11 email_service.py --manage --profile prueba_correo
```

**Saving configuration does not send emails.** Each project will provide the profile identifier through its Setup Manager integration; end users will not need to enter it.

## Dynamic Variables

Each automation must declare and document the variables it actually provides. `variables.example.json` is only an example and does not represent a confirmed contract for VCB List Report.

Example template:

```text
Hello,
The report for {fiscal_period}, FY{fiscal_year}, was generated on {report_date}.
Best regards,
Finance Automation Team
```

Example `values.json` file for testing:

```json
{
  "report_date": "12/18/2026",
  "fiscal_period": "P4",
  "fiscal_year": "2027"
}
```

Unknown variables or variables without values are rejected before sending when a registry is provided. Dynamic values are HTML-escaped during HTML generation so they are not interpreted as markup.

## PowerShell Usage

### 1. Validation Without Sending (DRY RUN)

```powershell
py -3.11 email_service.py --profile prueba_rich --variables-registry variables.example.json --vars values.json
```

No email is sent unless `--send` is included.

### 2. Supervised Actual Sending

First review the profile recipients and use only an authorized test address:

```powershell
py -3.11 email_service.py --profile prueba_rich --variables-registry variables.example.json --vars values.json --send --idempotency-key prueba_rich.test001
```

To attach files, add `--attachment` once per file:

```powershell
py -3.11 email_service.py --profile prueba_rich --variables-registry variables.example.json --vars values.json --send --idempotency-key prueba_rich.test002 --attachment "C:\test\sample.xlsx" --attachment "C:\test\sample.pdf"
```

**Never reuse a key for a different notification.** Repeating the same request with the same key returns `DUPLICATE_BLOCKED` without sending again.

## Public Python API

Import:

```python
from finance_email_service import check_configuration, configure, send_email
```

Operations:

| Function | Purpose |
|---|---|
| `check_configuration(profile_id)` | Checks whether the profile can be loaded and validated; returns `bool`. |
| `configure(profile_id, project_name, variable_registry=None)` | Opens the graphical interface for a project in an interactive session; returns `bool`. |
| `send_email(profile_id, *, variables=None, attachments=(), dry_run=True, timeout=120, variable_registry=None, idempotency_key=None)` | Validates and, if authorized, requests sending; returns `EmailResult`. |

Supervised integration example:

```python
from finance_email_service import check_configuration, configure, send_email

PROFILE = "vcb_report"
REGISTRY = "variables.json"

if not check_configuration(PROFILE):
    if not configure(PROFILE, "VCB List Report", variable_registry=REGISTRY):
        raise RuntimeError("Email configuration incomplete")

result = send_email(
    PROFILE,
    variables={"report_date": "12/18/2026"},
    variable_registry=REGISTRY,
    attachments=[],
    dry_run=True,
)
print(result.status, result.operation_id)
```

The example uses DRY RUN. For an actual send, the application must set `dry_run=False` and provide a stable idempotency key after validating recipients, files, and process authorization.

### Send Result

`EmailResult` contains:

- `status`: operation status.
- `operation_id`: internal attempt identifier.
- `detail`: optional details.

| Status | Meaning | Recommended Action |
|---|---|---|
| `DRY_RUN` | Validation without sending | Continue testing. |
| `FOUND_IN_SENT` | Message found in Sent Items | Log the result; do not assume delivery. |
| `NOT_VERIFIED` | Could not confirm the message in Sent Items | Review manually; do not automatically resend. |
| `ERROR_UNCERTAIN` | Error with a potentially ambiguous outcome | Investigate before any retry. |
| `DUPLICATE_BLOCKED` | Key was already registered | Do not resend; review the previous attempt. |

CLI exit codes: `0` for DRY RUN or `FOUND_IN_SENT`; `3` for `NOT_VERIFIED`; `4` for uncertain error; `6` for blocked duplicate. Other validation errors may return `1`; canceled configuration may return `2`, and an unprepared project profile may return `5`.

## Idempotency and SQLite

Every actual send requires an `idempotency_key`. Before requesting sending through Outlook, the module registers the key using SQLite transactions to prevent two local processes from claiming the same operation simultaneously.

Conceptual key example for a notification:

```text
vcb.FY2027.P04.rev1
```

The key must identify a **specific business notification**, not merely a random execution. A corrected report may require a different revision, explicitly authorized.

**Limitations:** The registry is local to the user and computer. It does not prevent duplicates across multiple computers and does not guarantee exactly-once delivery. An ambiguous attempt remains blocked until manually investigated.

## Outlook Verification

V1.7.1 does not add `[Ref:...]` to the subject. Instead, it writes an identifier to a MAPI property on the message and searches for that identifier in Sent Items.

The property was verified in the corporate tests performed for this version, but it must be tested again on other computers and accounts. If it is not preserved or Outlook does not synchronize in time, the service returns `NOT_VERIFIED` rather than relying on subject matching.

## Current Validations and Limits

- At least one To recipient.
- Up to **50 recipients** in total.
- No duplicate addresses across To, CC, and BCC.
- Nonempty subject and body.
- Up to **10 attachments**.
- Maximum **20 MiB per file** and **25 MiB combined**.
- Allowed extensions: `.xlsx`, `.xlsm`, `.xls`, `.csv`, `.pdf`, `.txt`, `.docx`, `.pptx`, `.zip`.
- Files must exist, be readable, and be nonempty.

These are preventive limits: they do not guarantee Exchange will accept the message. Extension-based validation **does not** replace malware scanning or confidential-information classification.

## Automated Tests

```powershell
py -3.11 -m unittest discover -s tests -v
```

**Latest reported Windows result:** 25 passing tests for V1.7.1 after fixing SQLite cleanup. The complete V1.7.1 package also includes an additional SQLite file-release test; if that package is used, the expected total is 26.

Manual tests performed: configuration, persistence, rich-text editor, HTML sending, attachments, Sent Items correlation, and blocking a second attempt with the same key.

## Security and Distribution

- Do not store credentials in code or profiles.
- Do not commit real profiles, personal addresses, financial messages, reports, or SQLite databases to Git.
- Review authorized recipients before attaching financial information.
- Keep DRY RUN as the default.
- Do not delete or overwrite files outside the module.
- Do not automatically retry ambiguous states.
- Use Outlook Classic on the computer running the service.
- Validate installation on the responsible user's computer before considering it production-ready.

Minimal `.gitignore` example:

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
*.sqlite3
*.sqlite3-*
email_log.jsonl
values.json
```

## Status and Next Steps

**v1.7.1-rc1: Candidate for supervised integration.** It is not yet considered a final enterprise release or an unattended multi-computer sending solution.

- Freeze Email Service features for the first integration.
- Create **Setup Manager** as an independent repository to prepare dependencies and coordinate module configuration.
- Integrate Email Service with **VCB List Report**, defining the actual variable registry and idempotency key for each notification.
- Validate the end-to-end workflow and test it on the responsible user's computer.
- Consider Microsoft Graph, centralized coordination, and unattended execution in later versions.

**Design principle:** Email Service manages email; each automation decides *when*, *to whom*, and *what* to notify. Setup Manager will coordinate installation and configuration but will not implement email sending.
