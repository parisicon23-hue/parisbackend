import re
import secrets
from decimal import Decimal
from urllib.parse import quote

from django.utils.text import slugify as django_slugify

from apps.accounts.models import User
from apps.content.models import SiteSettings


def unique_slug(model, value, instance=None):
    base = django_slugify(value or "product") or "item"
    slug = base
    counter = 2
    qs = model.objects.all()
    if instance and instance.pk:
        qs = qs.exclude(pk=instance.pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def generate_order_reference():
    return "PBK-" + secrets.token_hex(3).upper()


def format_naira(value):
    if value is None:
        return "Contact for Price"
    amount = Decimal(str(value)).quantize(Decimal("0.01"))
    return "₦" + f"{amount:,.2f}".rstrip("0").rstrip(".")


def normalise_phone(value):
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("234") and len(digits) == 13:
        return digits
    if digits.startswith("0") and len(digits) == 11:
        return "234" + digits[1:]
    return digits


def build_whatsapp_url(message, number=None):
    if number is None:
        settings = SiteSettings.objects.first()
        number = settings.whatsapp_number if settings else ""
    digits = normalise_phone(number)
    if not digits:
        return ""
    return f"https://wa.me/{digits}?text={quote(message, safe='')}"


def log_action(user: User, action: str, model_name: str, object_id=None, description="", request=None):
    from apps.core.models import AuditLog

    ip = None
    ua = ""
    if request is not None:
        xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = (xff.split(",")[0].strip() or request.META.get("REMOTE_ADDR") or "")[:64]
        ua = request.META.get("HTTP_USER_AGENT", "")[:255]
    return AuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_id=str(object_id) if object_id else "",
        description=description[:1000],
        ip_address=ip,
        user_agent=ua,
    )
