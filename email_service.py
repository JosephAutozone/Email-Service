"""Legacy-compatible CLI entrypoint. Use finance_email_service.api for integrations."""
from finance_email_service.email_service import main
import sys
if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
