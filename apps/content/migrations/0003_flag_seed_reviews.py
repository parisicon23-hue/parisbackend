from django.db import migrations


def flag_seed_reviews(apps, schema_editor):
    Testimonial = apps.get_model("content", "Testimonial")
    for name, prefix in (
        ("Adebayo O.", "The vanity cabinet transformed our guest bathroom."),
        ("Ngozi E.", "Our kitchen faucet and sink arrived well packaged."),
        ("Chinedu M.", "We requested a bulk quote for a property project"),
        ("Unreviewed Demo", "This review is pending approval"),
    ):
        Testimonial.objects.filter(customer_name=name, quote__startswith=prefix).update(
            is_demo=True, is_approved=False, is_featured=False
        )


class Migration(migrations.Migration):
    dependencies = [("content", "0002_sitesettings_hero_secondary_link_testimonial_is_demo")]
    operations = [migrations.RunPython(flag_seed_reviews, migrations.RunPython.noop)]
