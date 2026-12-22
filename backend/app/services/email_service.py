import logging
import smtplib
from email.message import EmailMessage
from html import escape

from app.core.config import settings
from app.core.exceptions import AppError

logger = logging.getLogger("auther.email")


class EmailService:
    def send_invite(self, to_email: str, link: str) -> None:
        self._send(
            to_email,
            "Defina sua senha no Auther",
            "Use o botão abaixo para definir sua senha.",
            link,
            "Definir senha",
        )

    def send_reset(self, to_email: str, link: str) -> None:
        self._send(
            to_email,
            "Redefina sua senha no Auther",
            "Use o botão abaixo para definir uma nova senha.",
            link,
            "Definir nova senha",
        )

    def send_verification(self, to_email: str, link: str) -> None:
        self._send(
            to_email,
            "Confirme seu e-mail no Auther",
            "Use o botão abaixo para confirmar seu e-mail.",
            link,
            "Confirmar e-mail",
        )

    def _send(self, to_email: str, subject: str, intro: str, link: str, cta: str) -> None:
        if not settings.SMTP_HOST or not settings.SMTP_FROM:
            logger.error("SMTP não configurado")
            raise AppError(503, "Envio de e-mail não configurado")
        safe_link = escape(link, quote=True)
        safe_cta = escape(cta)
        safe_intro = escape(intro)
        plain = f"{intro}\n\n{cta}:\n{link}\n"
        html = (
            "<!DOCTYPE html><html><body style=\"margin:0;padding:24px;"
            "font-family:Arial,Helvetica,sans-serif;background:#f5f7fa;color:#1a1a1a;\">"
            "<table role=\"presentation\" width=\"100%\" cellspacing=\"0\" cellpadding=\"0\" "
            "style=\"max-width:480px;margin:0 auto;background:#ffffff;border-radius:12px;"
            "padding:32px 24px;\">"
            f"<tr><td style=\"font-size:16px;line-height:1.5;\">{safe_intro}</td></tr>"
            "<tr><td style=\"padding-top:28px;text-align:center;\">"
            f"<a href=\"{safe_link}\" style=\"display:inline-block;padding:14px 28px;"
            "background:#084d6e;color:#ffffff;text-decoration:none;border-radius:8px;"
            f"font-size:16px;font-weight:bold;\">{safe_cta}</a>"
            "</td></tr>"
            "<tr><td style=\"padding-top:24px;font-size:12px;line-height:1.4;color:#667085;\">"
            "Se o botão não abrir, copie e cole este endereço no navegador do celular:<br>"
            f"<span style=\"word-break:break-all;color:#084d6e;\">{escape(link)}</span>"
            "</td></tr></table></body></html>"
        )
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = settings.SMTP_FROM
        message["To"] = to_email
        message.set_content(plain)
        message.add_alternative(html, subtype="html")
        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                smtp.starttls()
                if settings.SMTP_USER:
                    smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.send_message(message)
        except AppError:
            raise
        except Exception:
            logger.exception("falha no envio de e-mail")
            raise AppError(503, "Não foi possível enviar o e-mail") from None
        logger.info("e-mail enviado")
