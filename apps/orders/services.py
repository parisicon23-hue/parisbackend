from decimal import Decimal

from apps.content.models import SiteSettings
from apps.core.utils import build_whatsapp_url, format_naira


def build_order_message(items, reference, customer_name="", location="", notes="", estimated_total=None, site_url=""):
    """Build the canonical WhatsApp order message from validated cart items."""
    site_url = (site_url or "").rstrip("/")
    lines = [
        "Hello Paris Bathroom & Kitchen Solutions,",
        "",
        "I would like to place an order for the following products:",
        "",
        f"Order Reference: {reference}",
        "",
    ]
    total = Decimal(str(estimated_total or 0))
    for index, item in enumerate(items, start=1):
        lines.append(f"{index}. {item['product_name']}")
        lines.append(f"SKU: {item['sku'] or '-'}")
        if item.get("variant_name"):
            lines.append(f"Variant: {item['variant_name']}")
        lines.append(f"Quantity: {item['quantity']}")
        lines.append(f"Unit Price: {format_naira(item['unit_price'])}")
        lines.append(f"Subtotal: {format_naira(item['subtotal'])}")
        if site_url and item.get("slug"):
            lines.append(f"Link: {site_url}/product/{item['slug']}")
        lines.append("")
    lines.append(f"Estimated Order Total: {format_naira(total)}")
    lines.append("")
    lines.append(f"Customer Name: {customer_name or 'Not provided'}")
    lines.append(f"Delivery Location: {location or 'Not provided'}")
    lines.append(f"Additional Notes: {notes or 'None'}")
    lines.append("")
    lines.append("Please confirm product availability, delivery charges and payment details.")
    lines.append("")
    lines.append("Thank you.")
    return "\n".join(lines)


def whatsapp_url_for(message):
    settings = SiteSettings.objects.first()
    return build_whatsapp_url(message, settings.whatsapp_number if settings else "")
