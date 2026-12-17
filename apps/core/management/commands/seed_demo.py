"""Populate clearly labelled demonstration data for local development."""
import io
import os
import random
import secrets

from django.conf import settings as django_settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from apps.accounts.models import User
from apps.catalog.models import Brand, Category, Collection, Product, ProductImage, ProductSpecification, ProductVariant
from apps.content.models import Banner, FAQ, SEOMetadata, SiteSettings, Testimonial
from apps.core.models import AuditLog

CATEGORIES = [
    "Bathroom Accessories", "Kitchen Accessories", "Water Closets", "Wash Hand Basins",
    "Bathroom Vanity Cabinets", "Faucets and Taps", "Shower Systems", "Bathtubs",
    "Kitchen Sinks", "Water Heaters", "Mirrors and LED Mirrors", "Spa and Wellness Equipment",
]

PRODUCTS = [
    ("Luxury Bathroom Vanity Cabinet", "Bathroom Vanity Cabinets", "Paris Signature", 250000, 320000, "White and Gold", "Engineered wood with ceramic basin"),
    ("Modern Kitchen Faucet", "Faucets and Taps", "Paris Signature", 35000, 45000, "Brushed Gold", "Solid brass body"),
    ("Freestanding Bathtub", "Bathtubs", "Aqua Luxe", 680000, None, "Ivory", "Acrylic shell with reinforced base"),
    ("Wall Hung Water Closet", "Water Closets", "Ceramica", 185000, 220000, "Gloss White", "Porcelain with soft-close seat"),
    ("Pedestal Wash Hand Basin", "Wash Hand Basins", "Ceramica", 95000, None, "White", "Vitreous china"),
    ("Rainfall Shower System", "Shower Systems", "Aqua Luxe", 145000, 175000, "Chrome", "Stainless steel with rainfall head"),
    ("Double Bowl Kitchen Sink", "Kitchen Sinks", "Paris Signature", 120000, None, "Stainless Steel", "304 stainless steel"),
    ("LED Illuminated Mirror", "Mirrors and LED Mirrors", "Lumi", 155000, 190000, "Daylight", "Tempered glass with LED strip"),
    ("Electric Water Heater 50L", "Water Heaters", "Thermoflow", 240000, None, "White", "Enamelled steel tank"),
    ("Bathroom Towel Rail", "Bathroom Accessories", "Paris Signature", 28000, 36000, "Matte Black", "Stainless steel"),
    ("Kitchen Cabinet Pull Handles", "Kitchen Accessories", "Paris Signature", 12000, None, "Gold", "Brushed brass"),
    ("Corner Jetted Bath", "Spa and Wellness Equipment", "Aqua Luxe", 890000, None, "White", "Hydrotherapy jets"),
    ("Slim Vanity with Basin", "Bathroom Vanity Cabinets", "Paris Signature", 175000, 210000, "Walnut", "Moisture-resistant board"),
    ("Deck Mounted Basin Mixer", "Faucets and Taps", "Aqua Luxe", 42000, None, "Chrome", "Brass with ceramic cartridge"),
    ("Smart Toilet Bidet Seat", "Water Closets", "Ceramica", 210000, 260000, "White", "Electronic bidet functions"),
    ("Undermount Kitchen Sink", "Kitchen Sinks", "Paris Signature", 98000, None, "Brushed Steel", "304 stainless steel"),
    ("Walk-in Shower Enclosure", "Shower Systems", "Aqua Luxe", 320000, 380000, "Clear Glass", "Tempered glass with frame"),
    ("Round Backlit Mirror", "Mirrors and LED Mirrors", "Lumi", 78000, None, "Warm Light", "Tempered glass"),
    ("Countertop Basin", "Wash Hand Basins", "Ceramica", 67000, 82000, "Ivory", "Ceramic"),
    ("Premium Towel Warmer", "Spa and Wellness Equipment", "Thermoflow", 145000, None, "Gold", "Stainless steel"),
]

PALETTES = [
    ((13, 42, 69), (201, 162, 39)),
    ((21, 43, 46), (217, 198, 154)),
    ((42, 31, 28), (201, 162, 39)),
]


def make_image(text, width=1200, height=900, variant=0):
    bg1, bg2 = PALETTES[variant % len(PALETTES)]
    img = Image.new("RGB", (width, height), bg1)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        color = tuple(int(bg1[i] * (1 - t) + bg2[i] * t) for i in range(3))
        draw.line((0, y, width, y), fill=color)
    # stylised product plinth
    draw.rounded_rectangle((int(width * 0.22), int(height * 0.38), int(width * 0.78), int(height * 0.78)), radius=28, outline="#f5f1e8", width=4)
    draw.rectangle((int(width * 0.28), int(height * 0.52), int(width * 0.72), int(height * 0.74)), fill=(245, 241, 232))
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia.ttf", 48)
        small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Georgia.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
        small = font
    draw.text((60, 55), "PARIS", font=font, fill="#f5f1e8")
    draw.text((60, 115), "BATHROOM & KITCHEN SOLUTIONS", font=small, fill="#c9a227")
    words = text.split()
    lines = []
    line = ""
    for word in words:
        if len(line) + len(word) > 20:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    lines.append(line)
    y = height - 90 - len(lines) * 44
    for ln in lines[:3]:
        draw.text((60, y), ln, font=small, fill="#f5f1e8")
        y += 44
    out = io.BytesIO()
    img.save(out, "WEBP", quality=85)
    out.seek(0)
    return out


class Command(BaseCommand):
    help = "Seed development-only demonstration content (never use in production)."

    def add_arguments(self, parser):
        parser.add_argument("--without-media", action="store_true", help="Skip illustrative images for a database-only fixture.")
        parser.add_argument("--flush", action="store_true", help="Delete existing demo data before seeding")

    def handle(self, *args, **options):
        if not django_settings.DEBUG:
            raise CommandError("Demo seeding is available only with DJANGO_DEBUG=true.")
        if options["flush"]:
            Product.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()
            Banner.objects.all().delete()
            Testimonial.objects.all().delete()
        self.stdout.write("Seeding demonstration data...")
        seed_media = not options["without_media"]

        settings = SiteSettings.get()
        settings.is_demo = True
        if not settings.announcement:
            settings.announcement = "Ask our team about product availability and delivery."
        settings.site_url = "http://localhost:3000"
        settings.whatsapp_number = "2348000000000"
        settings.phone = "+234 800 000 0000"
        settings.email = "hello@parisbathandkitchen.example"
        settings.address = "Lagos, Nigeria — demonstration address, replace with verified business address."
        settings.business_hours = "Monday–Saturday, 9:00 AM – 6:00 PM (placeholder)"
        settings.google_maps_embed = "https://www.google.com/maps?q=Lagos,Nigeria&output=embed"
        settings.delivery_policy = "Delivery fees and timelines are confirmed by our sales team before payment."
        settings.return_policy = "Return requests are reviewed by our team. Please contact us with your order reference."
        settings.privacy_policy = "We collect only the information needed to respond to your enquiry and fulfil your order."
        settings.about_story = (
            "Paris Bathroom & Kitchen Solutions provides bathroom fittings, kitchen accessories and sanitary ware "
            "designed to enhance modern living spaces. We help homeowners, contractors, interior designers and "
            "property developers discover products that combine functionality, comfort and contemporary style."
        )
        settings.about_mission = "To make elegant, functional bathroom and kitchen products accessible to Nigerian customers through a simple, transparent enquiry experience."
        settings.seo_title = "Paris Bathroom & Kitchen Solutions | Premium Bathroom & Kitchen Products in Nigeria"
        settings.seo_description = "Shop premium bathroom fittings, kitchen accessories, sanitary ware and vanity cabinets in Lagos and across Nigeria."
        if seed_media and not settings.hero_image:
            settings.hero_image.save("hero.webp", ContentFile(make_image("Timeless Luxury", variant=0).getvalue()), save=False)
        settings.save()

        categories = {}
        for index, name in enumerate(CATEGORIES):
            category, _ = Category.objects.get_or_create(name=name, defaults={"slug": name.lower().replace(" ", "-"), "sort_order": index})
            if seed_media and not category.image:
                category.image.save(f"cat-{index}.webp", ContentFile(make_image(name, 800, 600, index).getvalue()), save=False)
                category.save()
            categories[name] = category

        brands = {}
        for name in ["Paris Signature", "Aqua Luxe", "Ceramica", "Lumi", "Thermoflow"]:
            brands[name], _ = Brand.objects.get_or_create(name=name, defaults={"slug": name.lower().replace(" ", "-")})

        for index, (name, category, brand, price, compare, colour, material) in enumerate(PRODUCTS):
            sku = f"PBK-{index + 1:03d}"
            product, created = Product.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "slug": name.lower().replace(" ", "-"),
                    "category": categories[category],
                    "brand": brands[brand],
                    "price": price,
                    "compare_at_price": compare,
                    "short_description": f"Premium {name.lower()} for elegant Nigerian homes and projects.",
                    "description": (
                        f"The {name} combines refined design with everyday practicality. Finished in {colour.lower()} "
                        f"and crafted from {material.lower()}, it is suited to contemporary bathrooms and kitchens. "
                        "Available for homeowners, designers and bulk purchasers. Availability, delivery and final pricing "
                        "are confirmed by our sales team."
                    ),
                    "status": "published",
                    "availability": "in_stock" if index == 0 or index % 7 else "out_of_stock",
                    "stock_quantity": 4 + (index * 3) % 22,
                    "colours": [colour, "Matte Black"] if index % 3 == 0 else [colour],
                    "finish": colour,
                    "material": material,
                    "dimensions": f"{600 + index * 10} × {450 + index * 5} × {180 + index * 2} mm",
                    "featured": index < 8,
                    "new_arrival": index % 3 == 0,
                    "view_count": random.randint(12, 480),
                    "published_at": timezone.now(),
                },
            )
            if created:
                for image_index in range(3 if seed_media else 0):
                    image = ProductImage(product=product, alt_text=f"{name} — view {image_index + 1}", sort_order=image_index, is_primary=image_index == 0)
                    image.image = ContentFile(make_image(name, variant=index + image_index).getvalue(), name=f"{sku}-{image_index + 1}.webp")
                    image.save()
                ProductVariant.objects.create(
                    product=product, name=colour, sku=f"{sku}-{colour.split()[0].upper()}",
                    price_adjustment=0, stock_quantity=product.stock_quantity, sort_order=0,
                )
                if index % 3 == 0:
                    ProductVariant.objects.create(
                        product=product, name="Matte Black", sku=f"{sku}-BLK",
                        price_adjustment=5000, stock_quantity=6, sort_order=1,
                    )
                for key, value in [("Material", material), ("Finish", colour), ("Dimensions", f"{600 + index * 10} × 450 mm"), ("Warranty", "Enquire for details")]:
                    ProductSpecification.objects.create(product=product, key=key, value=value)

        collection, created = Collection.objects.get_or_create(name="Signature Bathroom Edit", defaults={"slug": "signature-bathroom-edit", "featured": True})
        collection.products.set(Product.objects.filter(category__name__contains="Bathroom")[:8])

        for index, (title, subtitle, placement, cta) in enumerate(
            [
                ("Upgrade Your Bathroom", "Discover vanities, basins and fittings designed for modern living.", "promo", "Shop Bathroom"),
                ("Discover Modern Kitchen Essentials", "Sinks, faucets and accessories that make every kitchen work beautifully.", "promo", "Shop Kitchen"),
                ("Luxury Living Starts Here", "Curated collections for homes that value comfort and detail.", "collection", "View Collection"),
                ("Special Offers for Contractors and Developers", "Request a tailored quote for bulk purchases and projects.", "b2b", "Request a Quote"),
            ]
        ):
            banner, created = Banner.objects.get_or_create(
                title=title, defaults={"subtitle": subtitle, "placement": placement, "cta_label": cta, "cta_link": "/shop", "sort_order": index}
            )
            if seed_media and created and not banner.image:
                banner.image.save(f"banner-{index}.webp", ContentFile(make_image(title, 1600, 800, index).getvalue()), save=True)

        approved = [
            ("Adebayo O.", "Lagos", "The vanity cabinet transformed our guest bathroom. The finish is beautiful and the team answered every question."),
            ("Ngozi E.", "Abuja", "Our kitchen faucet and sink arrived well packaged. The WhatsApp ordering process was straightforward."),
            ("Chinedu M.", "Port Harcourt", "We requested a bulk quote for a property project and received a clear, helpful response."),
        ]
        for name, location, quote in approved:
            Testimonial.objects.get_or_create(customer_name=name, defaults={"location": location, "quote": quote, "rating": 5, "is_approved": False, "is_demo": True, "is_featured": False})
        Testimonial.objects.get_or_create(
            customer_name="Unreviewed Demo",
            defaults={"quote": "This review is pending approval and is never shown on the website.", "is_approved": False},
        )

        for question, answer in [
            ("How do I place an order?", "Add products to your cart, enter your details and tap Order via WhatsApp. Our team confirms availability, delivery and payment."),
            ("Do you deliver outside Lagos?", "Delivery assistance is available. Share your location at checkout and our sales team will confirm options and charges."),
            ("Can I request a bulk quote?", "Yes. Use the Request a Quote button and tell us about your project, quantities and delivery location."),
        ]:
            FAQ.objects.get_or_create(question=question, defaults={"answer": answer})

        for path, title, description in [
            ("/", settings.seo_title, settings.seo_description),
            ("/shop", "Shop Bathroom & Kitchen Products in Nigeria", "Browse bathroom fittings, kitchen accessories, sanitary ware and more."),
            ("/about", "About Paris Bathroom & Kitchen Solutions", "Learn about our approach to premium bathroom and kitchen products."),
            ("/contact", "Contact Paris Bathroom & Kitchen Solutions", "Contact our team by WhatsApp, phone or email for product enquiries."),
        ]:
            SEOMetadata.objects.get_or_create(page_path=path, defaults={"title": title, "description": description})

        if not User.objects.filter(email="admin@parisdemo.local").exists():
            supplied_password = os.environ.get("DEMO_ADMIN_PASSWORD")
            password = supplied_password or secrets.token_urlsafe(24)
            User.objects.create_superuser("admin@parisdemo.local", password, full_name="Demo Administrator")
            if not supplied_password:
                self.stdout.write(self.style.WARNING(f"Demo admin: admin@parisdemo.local / {password}"))

        AuditLog.objects.get_or_create(action="other", model_name="System", description="Demonstration data seeded for local development.")
        self.stdout.write(self.style.SUCCESS(f"Seeded {Product.objects.count()} demo products and {Category.objects.count()} categories."))
