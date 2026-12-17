"""SMTP backend that survives networks where port 587 is blocked.

The project talks to Gmail over the submission port (587, STARTTLS). Some
networks or ISPs block that port while still allowing implicit SSL on 465.
Without a fallback the order confirmation mails would silently never go out,
so the backend retries over SSL before it gives up.
"""

import smtplib

from django.core.mail.backends.smtp import EmailBackend


class ResilientSMTPBackend(EmailBackend):
    """SMTP backend that falls back to implicit SSL (port 465)."""

    fallback_port = 465

    def open(self):
        if self.connection:
            return self.connection

        try:
            return super().open()
        except (OSError, smtplib.SMTPException):
            if self.use_ssl or self.port == self.fallback_port:
                raise
            # The submission port is unreachable, try implicit SSL instead.
            self.port = self.fallback_port
            self.use_ssl = True
            self.use_tls = False
            self.attempted_ntls = True
            return super().open()
