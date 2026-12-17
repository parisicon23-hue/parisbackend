import secrets

from django.conf import settings
from django.db import models

if settings.USE_MONGODB:
    from django_mongodb_backend.transaction import atomic
else:
    from django.db.transaction import atomic


def generate_record_id():
    # Preserve JSON numeric IDs within JavaScript's safe integer range.
    return secrets.randbelow((1 << 52) - (1 << 32)) + (1 << 32)


class StoreModel(models.Model):
    if settings.USE_MONGODB:
        id = models.BigIntegerField(db_column="_id", primary_key=True, default=generate_record_id, editable=False)

    class Meta:
        abstract = True


def with_prefetch(queryset, *fields):
    return queryset if settings.USE_MONGODB else queryset.prefetch_related(*fields)


def is_mongo_write_conflict(error):
    if not settings.USE_MONGODB:
        return False
    from pymongo.errors import PyMongoError

    cause = error.__cause__
    return any(
        isinstance(candidate, PyMongoError) and candidate.has_error_label("TransientTransactionError")
        for candidate in (error, cause)
    )
