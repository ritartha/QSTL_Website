"""Sends mail through a Google Apps Script web app over HTTPS, for hosts that block SMTP."""
import os

import requests
from django.core.mail.backends.base import BaseEmailBackend


class AppsScriptBackend(BaseEmailBackend):
    def send_messages(self, messages):
        sent = 0
        for m in messages:
            try:
                r = requests.post(os.environ["MAIL_SCRIPT_URL"], timeout=20, json={
                    "secret": os.environ["MAIL_SCRIPT_SECRET"],
                    "to": ",".join(m.to), "subject": m.subject, "body": m.body,
                })
                if r.text != "ok":
                    raise RuntimeError(f"Mail script did not accept the message (HTTP {r.status_code})")
                sent += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return sent
