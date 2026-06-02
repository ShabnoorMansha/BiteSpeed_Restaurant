import json  # 🎯 Checkout k liye added
import stripe  # 🚀 Stripe integration k liye added
from django.conf import settings  # Stripe keys read karne k liye
from django.http import JsonResponse  # 🎯 Checkout k liye added
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from rest_framework import viewsets, permissions, filters
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend

from .models import Restaurant, Category, MenuItem, Order, OrderItem, Review
from .serializers import (
    UserSerializer, RestaurantSerializer, CategorySerializer, 
    MenuItemSerializer, OrderSerializer, ReviewSerializer
)

# 🚀 Stripe Secret Key Initialize Karein
stripe.api_key = settings.STRIPE_SECRET_KEY

# --- DRF API PAGINATION ---
class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

# --- DRF API VIEWSETS ---
class RestaurantViewSet(viewsets.ModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name', 'address']

class MenuItemViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['restaurant', 'category']
    search_fields = ['name', 'description']
    ordering_fields = ['price']

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        items_data = self.request.data.get('items', [])
        order = serializer.save(user=self.request.user)
        total = 0
        for item in items_data:
            menu_item = MenuItem.objects.get(id=item['menu_item'])
            qty = int(item['quantity'])
            total += menu_item.price * qty
            OrderItem.objects.create(order=order, menu_item=menu_item, quantity=qty, price=menu_item.price)
        order.total_amount = total
        order.save()

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

# --- DJANGO TEMPLATE VIEWS (FRONTEND) ---
def home_view(request):
    query = request.GET.get('search', '').strip()
    if query:
        restaurants = Restaurant.objects.filter(name__icontains=query)
    else:
        restaurants = Restaurant.objects.all()
    return render(request, 'core/home.html', {'restaurants': restaurants, 'query': query})

def menu_view(request, restaurant_id):
    restaurant = Restaurant.objects.get(id=restaurant_id)
    categories = Category.objects.all()
    query = request.GET.get('search', '')
    cat_slug = request.GET.get('category', '')
    
    items = MenuItem.objects.filter(restaurant=restaurant)
    
    if query:
        items = items.filter(name__icontains=query)
    if cat_slug:
        items = items.filter(category__slug=cat_slug)
        
    return render(request, 'core/menu.html', {
        'restaurant': restaurant, 'categories': categories, 'items': items
    })
    
@login_required(login_url='login-web')
def cart_view(request):
    # 🎯 FIX: Jab user Stripe payment karke wapas cart par aaye to status 'In the Kitchen' ho jaye
    if request.GET.get('payment') == 'success' and request.GET.get('order_id'):
        try:
            order_id = request.GET.get('order_id')
            order = Order.objects.get(id=order_id, user=request.user)
            if order.status == 'Pending Payment':
                order.status = 'In the Kitchen'  # Status update tracking confirm
                order.save()
        except Order.DoesNotExist:
            pass
            
    return render(request, 'core/cart.html')

@login_required(login_url='login-web')
def orders_view(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'core/orders.html', {'orders': orders})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.GET.get('next', 'home-web')
            return redirect(next_url)
    else:
        form = AuthenticationForm()
    return render(request, 'core/login.html', {'form': form})

def restaurants_view(request):
    restaurants = Restaurant.objects.all()
    return render(request, 'core/restaurants.html', {'restaurants': restaurants})


# 🎯 INTEGRATED STRIPE & COD CHECKOUT GATEWAY
@login_required(login_url='login-web')
def checkout_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            restaurant_id = data.get('restaurant_id')
            items_data = data.get('items', [])
            payment_method = data.get('payment_method', 'ONLINE') # 🛠️ COD check logic added

            if not items_data:
                return JsonResponse({'success': False, 'message': 'Cart is empty.'})

            restaurant = Restaurant.objects.get(id=restaurant_id)
            
            # Initial Status Management
            initial_status = 'In the Kitchen' if payment_method == 'COD' else 'Pending Payment'
            
            # 1. Main Order Object Creation
            order = Order.objects.create(
                user=request.user,
                restaurant=restaurant,
                status=initial_status
            )

            # Extra Safety mapping: Agar aapne database mein payment_method field add ki hai
            if hasattr(order, 'payment_method'):
                order.payment_method = payment_method

            total = 0
            stripe_line_items = []
            
            # 2. Link Items Array Loop mapping
            for item in items_data:
                menu_item = MenuItem.objects.get(id=item['menu_item_id'])
                qty = int(item['quantity'])
                total += menu_item.price * qty
                
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=qty,
                    price=menu_item.price
                )

                # Stripe dynamic array loading (Only if method is ONLINE)
                if payment_method == 'ONLINE':
                    stripe_line_items.append({
                        'price_data': {
                            'currency': 'pkr',
                            'product_data': {
                                'name': menu_item.name,
                            },
                            'unit_amount': int(menu_item.price * 100),
                        },
                        'quantity': qty,
                    })
            
            # 3. Dynamic Field Allocation
            if hasattr(order, 'total_amount'):
                order.total_amount = total
            elif hasattr(order, 'total'):
                order.total = total
                
            order.save()

            # 🛠️ STRIFIELD VS CASH CONTROL FORKING LOGIC
            if payment_method == 'COD':
                # Direct JSON clear parameter setup pass on frontend routing
                return JsonResponse({
                    'success': True,
                    'is_cod': True,
                    'redirect_url': '/cart/?payment=success'
                })
            
            else:
                # 4. Stripe Hosted Checkout Routing 
                checkout_session = stripe.checkout.Session.create(
                    payment_method_types=['card'],
                    line_items=stripe_line_items,
                    mode='payment',
                    # Dynamic order verification lookup logic injected inside return endpoint string URL mapping
                    success_url=f'http://127.0.0.1:8000/cart/?payment=success&order_id={order.id}', 
                    cancel_url='http://127.0.0.1:8000/cart/?payment=cancelled',
                )

                return JsonResponse({
                    'success': True, 
                    'is_cod': False,
                    'stripe_url': checkout_session.url
                })

        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})

    return JsonResponse({'success': False, 'message': 'Invalid request method.'})