from django.db import migrations


def set_business_contact_details(apps, schema_editor):
    site_settings = apps.get_model("content", "SiteSettings").objects.using(schema_editor.connection.alias)
    site_settings.filter(pk=1, is_demo=False).update(
        tagline="Quality and integrity in everything we do.",
        phone="+234 907 080 1613",
        email="parisicon23@gmail.com",
        address="Block 7, Shop 7, 2nd Floor, Agric Odun Ade B/Stop, Badagry Expressway, Lagos.",
        instagram_url="https://www.instagram.com/premium_builder_max/",
    )


class Migration(migrations.Migration):
    dependencies = [("content", "0002_set_storefront_whatsapp")]

    operations = [migrations.RunPython(set_business_contact_details, migrations.RunPython.noop, atomic=False)]
