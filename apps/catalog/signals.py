from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from apps.catalog.models import Category, Collection, ProductImage


@receiver(post_delete, sender=ProductImage)
@receiver(post_delete, sender=Category)
@receiver(post_delete, sender=Collection)
def delete_files(sender, instance, **kwargs):
    for name in ("image", "thumbnail"):
        field = getattr(instance, name, None)
        if field:
            transaction.on_commit(lambda field=field: field.storage.delete(field.name))
