from django.urls import path
from . import views 
urlpatterns= [
    path('',views.home,name="home"),
    path('register',views.register,name="register"),
    path('login',views.login_page,name="login"),
    path('logout',views.logout_page,name="logout"),
    path('cart',views.cart_page,name="cart"),
    path('fav',views.fav_page,name="fav"),
    path('favviewpage',views.favviewpage,name="favviewpage"),
    path('remove_fav/<str:fid>',views.remove_fav,name="remove_fav"),
    path('remove_cart/<str:cid>',views.remove_cart,name="remove_cart"),
    path('collections/',views.collections,name="collections"),
    path('collections/<str:name>',views.collectionsview,name="collectionsview"),
    path('collections/<str:cname>/<str:pname>',views.product_details,name="product_details"),
    path('addtocart',views.add_to_cart,name="addtocart"),
    path('checkout/', views.checkout, name='checkout'),

path(
    'order-success/<int:order_id>/',
    views.order_success,
    name='order_success'
),

path(
    'my-orders/',
    views.my_orders,
    name='my_orders'
),
path(
    'buy-now/<int:pid>/',
    views.buy_now,
    name='buy_now'
),

path(
    'buy-now-checkout/',
    views.buy_now_checkout,
    name='buy_now_checkout'
),
]
