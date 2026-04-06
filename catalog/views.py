from django.shortcuts import render, get_object_or_404, redirect 
from django.core.paginator import Paginator
from .models import Category, Product
from django.db.models import Q
from decimal import Decimal, InvalidOperation
from django.contrib import messages 
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from orders.models import Order
from .filters import ProductFilter
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from .models import Post
from django.http import JsonResponse

# --- РЕГИСТРАЦИЯ И ПРОФИЛЬ ---

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('catalog:home')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'catalog/my_orders.html', {'orders': orders})

# --- КАТАЛОГ ---

def home(request):
    categories = Category.objects.all()
    # Берем последние 6 активных товаров для главной
    featured_products = Product.objects.filter(is_active=True).order_by('-id')[:6]
    
    return render(request, "catalog/home.html", {
        "categories": categories,
        "featured_products": featured_products
    })

def category_list(request):
    categories = Category.objects.all()
    return render(request, "catalog/category_list.html", {"categories": categories})

def product_list_by_category(request, slug):
    """
    Основная функция для отображения товаров в категории с фильтрами.
    """
    category = get_object_or_404(Category, slug=slug)
    
    # Берем товары конкретной категории
    products = Product.objects.filter(category=category, is_active=True)
    
    # Инициализируем фильтр данными из GET-запроса
    # Именно этот объект 'filter' вернет поля поиска в шаблон
    filterset = ProductFilter(request.GET, queryset=products)
    
    # Пагинация по отфильтрованному списку (filterset.qs)
    paginator = Paginator(filterset.qs, 8) 
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "catalog/product_list.html", {
        "category": category,
        "filter": filterset,   # Это вернет форму фильтрации в HTML
        "page_obj": page_obj,
    })

def product_list(request):
    """
    Общий список товаров (если зашли не через категорию).
    """
    products = Product.objects.filter(is_active=True)
    filterset = ProductFilter(request.GET, queryset=products)
    
    paginator = Paginator(filterset.qs, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, 'catalog/product_list.html', {
        'filter': filterset,
        'page_obj': page_obj,
        'category': None,
    })

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    return render(request, "catalog/product_detail.html", {"product": product})

# --- КОРЗИНА ---

def cart_add(request, product_id):
    cart = request.session.get('cart', {})
    p_id = str(product_id)
    product = get_object_or_404(Product, id=product_id)

    current_qty = cart.get(p_id, 0)
    if product.stock > current_qty:
        cart[p_id] = current_qty + 1
        messages.success(request, f"Товар {product.name} добавлен в корзину.")
    else:
        messages.warning(request, "Извините, больше товара нет в наличии.")

    request.session['cart'] = cart
    request.session.modified = True 
    return redirect(request.META.get('HTTP_REFERER', 'catalog:home'))

def cart_detail(request):
    cart = request.session.get('cart', {})
    try:
        product_ids = [int(pid) for pid in cart.keys()]
    except ValueError:
        product_ids = []

    products = Product.objects.filter(id__in=product_ids)
    cart_items = []
    total_price = Decimal('0')
    total_quantity = 0

    for product in products:
        quantity = cart.get(str(product.id), 0)
        item_total = product.price * quantity
        total_price += item_total
        total_quantity += quantity
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'item_total': item_total,
        })

    return render(request, 'catalog/cart_detail.html', {
        'cart_items': cart_items,
        'total_price': total_price,
        'total_quantity': total_quantity,
        'positions_count': len(cart_items)
    })

def cart_update(request, product_id, action):
    cart = request.session.get('cart', {})
    p_id = str(product_id)
    product = get_object_or_404(Product, id=product_id)

    if p_id in cart:
        if action == 'plus':
            if product.stock > cart[p_id]:
                cart[p_id] += 1
            else:
                messages.warning(request, "Лимит наличия исчерпан.")
        elif action == 'minus':
            cart[p_id] -= 1
            if cart[p_id] <= 0:
                del cart[p_id]
        elif action == 'remove':
            del cart[p_id]

    request.session['cart'] = cart
    request.session.modified = True 
    return redirect('catalog:cart_detail')

# Список публикаций
class PostListView(ListView):
    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'

# Создание (только для Админов и Редакторов)
class PostCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Post
    fields = ['title', 'description', 'text', 'image', 'status']
    template_name = 'blog/post_form.html'
    permission_required = 'blog.add_post' 
    success_url = reverse_lazy('post_list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

# Редактирование (Автор или Админ)
class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    fields = ['title', 'description', 'text', 'image', 'status']
    template_name = 'blog/post_form.html'

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author or self.request.user.is_superuser

def like_post(request, pk):
    # Убеждаемся, что запрос пришел через POST и пользователь залогинен
    if request.method == "POST" and request.user.is_authenticated:
        # Ищем ПРОДУКТ по его первичному ключу (pk)
        product = get_object_or_404(Product, pk=pk)
        
        # Проверяем, поставил ли уже этот пользователь лайк этому товару
        if product.likes.filter(id=request.user.id).exists():
            product.likes.remove(request.user)
            liked = False
        else:
            product.likes.add(request.user)
            liked = True
            
        # Возвращаем актуальные данные для JavaScript
        return JsonResponse({
            'liked': liked, 
            'count': product.likes.count()
        })
    
    return JsonResponse({'error': 'Not authorized'}, status=403)