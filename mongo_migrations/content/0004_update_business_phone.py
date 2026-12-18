from django.db import migrations


def update_business_phone(apps, schema_editor):
    site_settings = apps.get_model("content", "SiteSettings").objects.using(schema_editor.connection.alias)
    site_settings.filter(pk=1, is_demo=False).update(phone="+234 706 626 6965")


class Migration(migrations.Migration):
    dependencies = [("content", "0003_set_business_contact_details")]

    operations = [migrations.RunPython(update_business_phone, migrations.RunPython.noop, atomic=False)]
