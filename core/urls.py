from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import (
    RestaurantViewSet, MenuItemViewSet, OrderViewSet, ReviewViewSet,
    home_view, menu_view, cart_view, orders_view, login_view, restaurants_view,
    checkout_view  # 🎯 1. Yahan checkout_view import kiya
)

# API Routers
router = DefaultRouter()
router.register(r'restaurants', RestaurantViewSet)
router.register(r'menuitems', MenuItemViewSet)
router.register(r'orders', OrderViewSet, basename='order')
router.register(r'reviews', ReviewViewSet)

urlpatterns = [
    # API endpoints (Inhein delete nahi karna tha)
    path('api/', include(router.urls)),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # Web views (Yahan humne changings ki hain)
    path('', home_view, name='home-web'),
    path('restaurants/', restaurants_view, name='restaurants-web'), # 🆕 Yeh aapka naya dedicated page add ho gya!
    path('restaurant/<int:restaurant_id>/', menu_view, name='menu-web'),
    path('cart/', cart_view, name='cart-web'),
    path('orders/', orders_view, name='orders-web'),
    path('login/', login_view, name='login-web'),
    
    # 🎯 2. NEWLY ADDED: LocalStorage checkout data receiver route
    path('checkout/', checkout_view, name='checkout'),
]