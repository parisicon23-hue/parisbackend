from django.db import migrations


def set_storefront_whatsapp(apps, schema_editor):
    site_settings = apps.get_model("content", "SiteSettings").objects.using(schema_editor.connection.alias)
    site_settings.get_or_create(pk=1, defaults={"announcement": ""})
    site_settings.filter(pk=1, whatsapp_number="", is_demo=False).update(whatsapp_number="2347066266965")


class Migration(migrations.Migration):
    dependencies = [("content", "0001_initial")]

    operations = [migrations.RunPython(set_storefront_whatsapp, migrations.RunPython.noop, atomic=False)]
