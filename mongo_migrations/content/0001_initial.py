import apps.core.db
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Banner',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=200)),
                ('subtitle', models.TextField(blank=True)),
                ('eyebrow', models.CharField(blank=True, max_length=100)),
                ('image', models.ImageField(blank=True, null=True, upload_to='banners/')),
                ('image_url', models.URLField(blank=True, help_text='Optional external image instead of upload')),
                ('cta_label', models.CharField(blank=True, max_length=100)),
                ('cta_link', models.CharField(blank=True, max_length=300)),
                ('placement', models.CharField(choices=[('promo', 'Promotional banner'), ('collection', 'Featured collection'), ('b2b', 'Bulk orders')], default='promo', max_length=20)),
                ('is_active', models.BooleanField(default=True)),
                ('sort_order', models.PositiveIntegerField(default=0)),
            ],
            options={
                'ordering': ['sort_order', '-id'],
            },
        ),
        migrations.CreateModel(
            name='FAQ',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('question', models.CharField(max_length=250)),
                ('answer', models.TextField()),
                ('sort_order', models.PositiveIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['sort_order', 'id'],
            },
        ),
        migrations.CreateModel(
            name='SEOMetadata',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('page_path', models.CharField(max_length=250, unique=True)),
                ('title', models.CharField(max_length=160)),
                ('description', models.CharField(blank=True, max_length=300)),
                ('og_image', models.ImageField(blank=True, null=True, upload_to='seo/')),
                ('canonical', models.URLField(blank=True)),
                ('robots', models.CharField(default='index, follow', max_length=100)),
            ],
            options={
                'ordering': ['page_path'],
            },
        ),
        migrations.CreateModel(
            name='SiteSettings',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('site_name', models.CharField(default='Paris Bathroom & Kitchen Solutions', max_length=150)),
                ('is_demo', models.BooleanField(default=False, editable=False)),
                ('tagline', models.CharField(default='Transforming Spaces. Elevating Living.', max_length=200)),
                ('logo', models.ImageField(blank=True, null=True, upload_to='settings/')),
                ('favicon', models.ImageField(blank=True, null=True, upload_to='settings/')),
                ('announcement', models.CharField(default='Complimentary delivery consultation on selected bathroom and kitchen collections.', max_length=300)),
                ('announcement_link', models.CharField(blank=True, max_length=300)),
                ('hero_headline', models.CharField(default='Elevate Your Home With Timeless Luxury.', max_length=250)),
                ('hero_description', models.TextField(default='Discover premium bathroom fittings, kitchen accessories and sanitary ware designed to bring elegance, comfort and functionality into your everyday spaces.')),
                ('hero_image', models.ImageField(blank=True, null=True, upload_to='content/')),
                ('hero_primary_cta', models.CharField(default='Shop Collection', max_length=100)),
                ('hero_primary_link', models.CharField(default='/shop', max_length=250)),
                ('hero_secondary_cta', models.CharField(default='Chat With Us', max_length=100)),
                ('hero_secondary_link', models.CharField(blank=True, max_length=250)),
                ('whatsapp_number', models.CharField(blank=True, default='', help_text='International format, digits only, no + or spaces', max_length=30)),
                ('phone', models.CharField(blank=True, max_length=40)),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('address', models.TextField(blank=True)),
                ('business_hours', models.TextField(blank=True)),
                ('google_maps_embed', models.TextField(blank=True)),
                ('instagram_url', models.URLField(blank=True)),
                ('facebook_url', models.URLField(blank=True)),
                ('tiktok_url', models.URLField(blank=True)),
                ('site_url', models.URLField(blank=True)),
                ('about_story', models.TextField(blank=True)),
                ('about_mission', models.TextField(blank=True)),
                ('delivery_policy', models.TextField(blank=True)),
                ('return_policy', models.TextField(blank=True)),
                ('privacy_policy', models.TextField(blank=True)),
                ('ga_measurement_id', models.CharField(blank=True, max_length=50)),
                ('meta_pixel_id', models.CharField(blank=True, max_length=50)),
                ('search_console_verification', models.CharField(blank=True, max_length=200)),
                ('seo_title', models.CharField(blank=True, max_length=160)),
                ('seo_description', models.CharField(blank=True, max_length=300)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Website settings',
                'verbose_name_plural': 'Website settings',
            },
        ),
        migrations.CreateModel(
            name='Testimonial',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('customer_name', models.CharField(max_length=120)),
                ('location', models.CharField(blank=True, max_length=120)),
                ('quote', models.TextField()),
                ('rating', models.PositiveSmallIntegerField(default=5)),
                ('is_approved', models.BooleanField(default=False)),
                ('is_demo', models.BooleanField(default=False, editable=False)),
                ('is_featured', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
