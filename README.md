# Email Service V1.1

Windows, Python 3.11, Outlook Classic. Preserves the existing user profiles under `%LOCALAPPDATA%\FinanceEmailService\profiles\<profile>`.

1. `py -3.11 -m pip install -r requirements.txt`
2. `py -3.11 -m unittest -v test_validation.py`
3. `py -3.11 email_service.py --profile prueba_correo --attachment "C:\test\sample.xlsx" --attachment "C:\test\sample.pdf"` (DRY RUN, no email)
4. Check recipients and file contents; then with Outlook Classic running, send ONCE: `py -3.11 email_service.py --profile prueba_correo --send --attachment "C:\test\sample.xlsx" --attachment "C:\test\sample.pdf"`
5. Confirm both attachments open at the receiving mailbox. Do not resend merely because Sent Items is delayed.

Limits: 50 recipients, 10 attachments, 20 MiB each, 25 MiB total. Allowed extensions: xlsx, xlsm, xls, csv, pdf, txt, docx, pptx, zip. Extension checking is not malware scanning or classification. Keep sensitive finance data out of test attachments. The UI still saves JSON/TXT internally and can be reopened with `--configure`. No email is sent during setup even with `--send`.

`FOUND_IN_SENT` is not delivery confirmation; `NOT_VERIFIED` does not mean the send failed. No automatic retry. No concurrency or duplicate prevention yet; supervised testing only.

## V1.2 - GUI de perfiles

Abrir administrador: `py -3.11 email_service.py --manage --profile prueba_correo`

- **Abrir perfil** carga los datos del perfil elegido.
- **Nuevo** permite crear otro perfil escribiendo un nombre nuevo (letras, números, `_` o `-`).
- **Destinatarios / Mensaje / Vista previa** son pestañas; la vista previa no envía.
- **Guardar configuración** actualiza los mismos JSON y TXT de V1.1.
- **Cerrar** no envía nada. Para enviar se sigue usando `--send` en la automatización.

La ventana se abre automáticamente si faltan los archivos del perfil. Esta versión no incluye selector de adjuntos en la GUI: los adjuntos siguen siendo definidos por cada proceso mediante `--attachment`. No se realizaron pruebas de interfaz en Windows; probar antes de distribuir.
