from decimal import Decimal

from django.db.models import Avg, Count
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from products.models import Review


@receiver([post_save, post_delete], sender=Review)
def update_product_rating(sender, instance, **kwargs):
    product = instance.product
    stats = Review.objects.filter(product=product, is_approved=True).aggregate(avg=Avg('rating'), count=Count('id'))
    product.rating_avg = Decimal(str(round(stats['avg'] or 0, 2)))
    product.rating_count = stats['count'] or 0
    product.save(update_fields=['rating_avg', 'rating_count'])
