# Finance Email Service V1.6 - Rich text

Based on the project source shared in Email-Service.md, including the V1.5.1 fixed footer. **Windows Outlook Classic integration still requires local validation.**

## New functionality

- Select text in the Message tab, then use **B**, **I**, or **U**.
- The editor stores a safe, restricted formatting representation in `body_rich.json` and keeps `body.txt` for backwards compatibility. Existing profiles without `body_rich.json` still use plain text.
- Preview displays formatting in Tkinter, without sending.
- `send_email` and the legacy CLI use Outlook `HTMLBody` if `body_rich.json` exists. Dynamic values are HTML-escaped before rendering.
- The module refuses to send if rich and plain copies disagree. It does not auto-delete or migrate existing files.

## Safe tests

1. Extract into a NEW folder. Do not overwrite the working V1.5.1 installation.
2. `py -3.11 -m unittest discover -s tests -v`
3. `py -3.11 email_service.py --profile prueba_rich --configure --variables-registry variables.example.json`
4. Configure a test recipient, subject and body. Select text and apply B/I/U, then insert `{report_date}`. Save.
5. Close and reopen the editor, check that formatting remains, then use **Vista previa**.
6. For dry run, create a small runtime values JSON containing `{"report_date":"12/18/2026"}` and execute `py -3.11 email_service.py --profile prueba_rich --variables-registry variables.example.json --vars values.json`. No email is sent.
7. Only after reviewing the configured recipients, send once with `--send` appended. Verify rendered formatting at recipient and any attachments. Never automatically retry an uncertain send.

## Notes

- HTML editor is intentionally limited to bold, italic and underline. It does not allow arbitrary HTML.
- Format applies to selected text, not to subsequent typing without a selection.
- This release does not provide guaranteed delivery, duplicate prevention or unattended production readiness.
- Keep profile files private; do not commit personal addresses, report content or user profile files to GitHub.
