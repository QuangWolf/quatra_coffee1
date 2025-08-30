from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from decimal import Decimal, InvalidOperation

from .models import Product, Order, OrderItem
from .forms import RegisterForm


def about(request):
    return render(request, 'store/about.html')


def home(request):
    query = request.GET.get('q', '').strip()
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    category = request.GET.get('category')

    products = Product.objects.all()

    # 🔍 Tìm kiếm
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    # 🏷️ Lọc loại
    if category:
        products = products.filter(category__iexact=category.strip())

    # 📑 Phân trang
    paginator = Paginator(products, 6)
    page_number = request.GET.get('page')
    products_page = paginator.get_page(page_number)

    return render(request, 'store/home.html', {
        'products': products_page,
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'category': category,
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    return render(request, 'store/product_detail.html', {'product': product})


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += 1
    else:
        cart[str(product_id)] = {
            'name': product.name,
            'price': float(product.price),  # lưu float cho nhẹ
            'quantity': 1,
        }

    request.session['cart'] = cart
    return redirect('cart')


def update_cart(request, product_id):
    """Cập nhật số lượng sản phẩm trong giỏ"""
    cart = request.session.get('cart', {})
    if request.method == "POST":
        quantity = int(request.POST.get("quantity", 1))
        if str(product_id) in cart:
            if quantity > 0:
                cart[str(product_id)]['quantity'] = quantity
            else:
                cart.pop(str(product_id))  # nếu số lượng <= 0 thì xóa luôn
        request.session['cart'] = cart
    return redirect('cart')


def remove_from_cart(request, product_id):
    """Xóa sản phẩm khỏi giỏ"""
    cart = request.session.get('cart', {})
    if str(product_id) in cart:
        cart.pop(str(product_id))
        request.session['cart'] = cart
    return redirect('cart')


def cart(request):
    cart = request.session.get('cart', {})
    total_price = sum(Decimal(str(item['price'])) * item['quantity'] for item in cart.values())
    return render(request, 'store/cart.html', {'cart': cart, 'total_price': total_price})


def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        return redirect('cart')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()

        if not name or not email:
            return render(request, 'store/checkout.html', {
                'error': 'Vui lòng nhập đầy đủ thông tin!',
                'cart': cart
            })

        order = Order.objects.create(name=name, email=email)

        total_price = Decimal("0.00")
        products = Product.objects.filter(pk__in=cart.keys())

        for product in products:
            quantity = cart[str(product.pk)]['quantity']
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=product.price
            )
            total_price += product.price * quantity

        # Lưu tổng tiền vào Order
        order.total_price = total_price
        order.save()

        request.session['cart'] = {}  # Xóa giỏ
        return render(request, 'store/order_success.html', {'order': order})

    return render(request, 'store/checkout.html', {'cart': cart})


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')  # cho user tự login lại
    else:
        form = RegisterForm()
    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    next_url = request.GET.get('next', 'home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(next_url)
    else:
        form = AuthenticationForm()
    return render(request, 'store/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('home')


def order_success(request):
    return render(request, 'store/order_success.html')
