import django_filters
from .models import Product
from django.db.models import Q

class ProductFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(method='filter_search', label='Поиск')

    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) | Q(description__icontains=value)
        )
    
    # Добавляем сортировку
    sort = django_filters.OrderingFilter(
        fields=(
            ('price', 'price'), # Сначала поле в БД, потом название для URL
            ('name', 'name'),
        ),
        field_labels={
            'price': 'Цена (по возрастанию)',
            '-price': 'Цена (по убыванию)',
            'name': 'Название (А-Я)',
            '-name': 'Название (Я-А)',
        },
        label='Сортировать по'
    )

    class Meta:
        model = Product
        fields = ['price']