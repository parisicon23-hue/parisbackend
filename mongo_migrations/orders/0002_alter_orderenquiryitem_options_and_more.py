from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='orderenquiryitem',
            options={'ordering': ['position', 'id']},
        ),
        migrations.AddField(
            model_name='orderenquiryitem',
            name='position',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
