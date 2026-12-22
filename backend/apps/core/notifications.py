import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _safe_send(*, subject, message, recipient_list):
    recipients = [email for email in recipient_list if email]
    if not recipients:
        return False
    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@edr.local")
    try:
        send_mail(subject, message, from_email, recipients, fail_silently=True)
        logger.info("notification_sent subject=%s recipients=%s", subject, recipients)
        return True
    except Exception:
        logger.exception("notification_failed subject=%s recipients=%s", subject, recipients)
        return False


def _user_email(user):
    return (getattr(user, "email", "") or "").strip()


def notify_application_submitted(application):
    user = application.customer
    return _safe_send(
        subject="EDR GROUPS PVT LTD: Application received",
        message=(
            f"Hello {user.get_full_name() or user.username},\n\n"
            f"Your purchase application ({application.public_id}) for {application.project.name} "
            f"has been received for ₹{application.amount}.\n"
            "Our team will review it and update you on the next steps.\n\n"
            "Thank you,\nEDR GROUPS PVT LTD"
        ),
        recipient_list=[_user_email(user)],
    )


def notify_purchase_approved(purchase):
    user = purchase.customer
    return _safe_send(
        subject="EDR GROUPS PVT LTD: Purchase application approved",
        message=(
            f"Hello {user.get_full_name() or user.username},\n\n"
            f"Your purchase ({purchase.public_id}) for {purchase.project.name} has been approved "
            f"for ₹{purchase.purchase_amount}.\n"
            "You can now track your payment schedule and cashback instalments from your dashboard.\n\n"
            "Thank you,\nEDR GROUPS PVT LTD"
        ),
        recipient_list=[_user_email(user)],
    )


def notify_payment_verified(payment):
    purchase = payment.purchase
    user = purchase.customer
    return _safe_send(
        subject="EDR GROUPS PVT LTD: Payment verified",
        message=(
            f"Hello {user.get_full_name() or user.username},\n\n"
            f"Your payment ({payment.public_id}) of ₹{payment.amount} for purchase {purchase.public_id} "
            f"has been verified.\nReference: {payment.reference or '-'}\n\n"
            "Thank you,\nEDR GROUPS PVT LTD"
        ),
        recipient_list=[_user_email(user)],
    )


def notify_cashback_paid(instalment):
    purchase = instalment.schedule.purchase
    user = purchase.customer
    return _safe_send(
        subject="EDR GROUPS PVT LTD: Cashback instalment paid",
        message=(
            f"Hello {user.get_full_name() or user.username},\n\n"
            f"Cashback instalment #{instalment.number} of ₹{instalment.amount} for purchase {purchase.public_id} "
            f"has been marked as paid.\nReference: {instalment.payment_reference or '-'}\n\n"
            "Thank you,\nEDR GROUPS PVT LTD"
        ),
        recipient_list=[_user_email(user)],
    )
