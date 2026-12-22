# Finance Email Service V1.5: Variable Registry

V1.5 adds a developer-owned variable registry to the **public Python API**. It does not add Setup Manager or HTML formatting. V1.4 CLI behavior remains compatible.

## Project integration

Each automation owns its `variables.json` (see `variables.example.json`) and documents the same variables in its README. Do not place the registry in the end user's editable profile. The project calls:

- `configure('vcb_report', 'VCB List Report', variable_registry='variables.json')` in interactive setup.
- `send_email('vcb_report', variables={'report_date':'12/18/2026'}, variable_registry='variables.json')` for DRY RUN (default).
- `send_email(..., dry_run=False)` only when a real send is explicitly authorized.

The editor lists each variable, its description and example. Select one and press **Insertar variable** to insert `{variable_name}` at the cursor. The editor rejects unknown placeholders when a registry is provided. At runtime, the API rejects unknown placeholders and missing values before Outlook is called.

**Compatibility:** Existing V1.4 profiles and plain-text messages remain readable. The legacy CLI has no registry argument; applications should use the public API to enforce their variable registry. The registry is optional for backward compatibility; project integrations should always provide it. This version does not automatically generate the project's README from the registry.

**Safety:** Template values are inserted as plain text. HTML formatting is not supported yet. `FOUND_IN_SENT` is not delivery confirmation. Do not automatically retry uncertain sends.

## Tests

`py -3.11 -m unittest discover -s tests -v`

GUI verification on Windows is still required. For a test profile, call `configure` with the example registry from a small integration script or Python console. No real email is needed to test variable insertion.

## GUI test without writing code

`py -3.11 email_service.py --profile prueba_variables --configure --variables-registry variables.example.json`

Enter a test sender, recipient, subject and body. In the Message tab, select a variable and click **Insertar variable**. Save without sending. For a DRY RUN with placeholders, supply both `--variables-registry variables.example.json` and `--vars` containing the runtime values.
