from django.contrib import admin
from .models import Restaurant, Category, MenuItem, Order, OrderItem, Review

# 🏢 Restaurant Admin Configuration
@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'phone', 'address')
    search_fields = ('name', 'phone')

# 📂 Category Admin Configuration
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

# 🍕 Menu Item Admin Configuration
@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'restaurant', 'category', 'price')
    list_filter = ('restaurant', 'category')
    search_fields = ('name', 'description')

# 🛒 Order Items Inline (Taaki Order ke andar hi items dikhein)
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0  # 0 karne se faltu blank rows nahi banengi admin panel mein

# 📦 Order Admin Configuration
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    # 🎯 FIX: 'total_price' ko 'total_amount' se replace kiya (Sahi Model Field Name)
    # 🎯 FIX: 'created_at' field agar model mein nahi hai to safe side ke liye sirf important fields rakhi hain
    list_display = ('id', 'user', 'restaurant', 'status')
    list_filter = ('status', 'restaurant')
    inlines = [OrderItemInline]

    # Agar aapke Order model mein 'total_amount' field mojud hai, to niche wali line ko un-comment (# hata) kar sakte hain:
    # list_display = ('id', 'user', 'restaurant', 'total_amount', 'status')

# ⭐ Review Admin Configuration
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'restaurant', 'rating')
    list_filter = ('rating', 'restaurant')