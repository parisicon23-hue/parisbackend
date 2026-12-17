import apps.core.db
import apps.core.utils
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('catalog', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ContactEnquiry',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=150)),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('phone', models.CharField(blank=True, max_length=40)),
                ('subject', models.CharField(blank=True, max_length=200)),
                ('message', models.TextField()),
                ('is_read', models.BooleanField(default=False)),
                ('staff_notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='OrderEnquiry',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('reference', models.CharField(db_index=True, default=apps.core.utils.generate_order_reference, max_length=32, unique=True)),
                ('client_reference', models.CharField(blank=True, max_length=80, null=True, unique=True)),
                ('status', models.CharField(choices=[('checkout_initiated', 'Checkout Initiated'), ('customer_contacted', 'Customer Contacted'), ('awaiting_confirmation', 'Awaiting Confirmation'), ('awaiting_payment', 'Awaiting Payment'), ('payment_confirmed', 'Payment Confirmed'), ('processing', 'Processing'), ('dispatched', 'Dispatched'), ('completed', 'Completed'), ('cancelled', 'Cancelled')], db_index=True, default='checkout_initiated', max_length=32)),
                ('customer_name', models.CharField(blank=True, max_length=150)),
                ('phone', models.CharField(blank=True, max_length=40)),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('delivery_location', models.CharField(blank=True, max_length=250)),
                ('notes', models.TextField(blank=True)),
                ('staff_notes', models.TextField(blank=True)),
                ('estimated_total', models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ('whatsapp_url', models.TextField(blank=True)),
                ('whatsapp_clicked', models.BooleanField(default=False)),
                ('confirmed_at', models.DateTimeField(blank=True, null=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['status', 'created_at'], name='orders_orde_status_31fc5d_idx'), models.Index(fields=['email'], name='orders_orde_email_219148_idx')],
            },
        ),
        migrations.CreateModel(
            name='OrderEnquiryItem',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('product_name', models.CharField(max_length=200)),
                ('sku', models.CharField(blank=True, max_length=80)),
                ('variant_name', models.CharField(blank=True, max_length=160)),
                ('quantity', models.PositiveIntegerField(default=1)),
                ('unit_price', models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ('subtotal', models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ('product_link', models.CharField(blank=True, max_length=500)),
                ('enquiry', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='orders.orderenquiry')),
                ('product', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='enquiry_items', to='catalog.product')),
                ('variant', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='catalog.productvariant')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='OrderStatusHistory',
            fields=[
                ('id', models.BigIntegerField(db_column='_id', default=apps.core.db.generate_record_id, editable=False, primary_key=True, serialize=False)),
                ('status', models.CharField(choices=[('checkout_initiated', 'Checkout Initiated'), ('customer_contacted', 'Customer Contacted'), ('awaiting_confirmation', 'Awaiting Confirmation'), ('awaiting_payment', 'Awaiting Payment'), ('payment_confirmed', 'Payment Confirmed'), ('processing', 'Processing'), ('dispatched', 'Dispatched'), ('completed', 'Completed'), ('cancelled', 'Cancelled')], max_length=32)),
                ('note', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('changed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ('enquiry', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='history', to='orders.orderenquiry')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
