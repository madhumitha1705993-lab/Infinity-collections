import json
import datetime

from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction

from shop.form import CustomUserForm

from .models import (
    category,
    product,
    cart as Cart,
    Favourite,
    Order,
    OrderItem
)


# ============================================================
# HOME
# ============================================================

def home(request):

    products = product.objects.filter(
        trending=True,
        status=False
    )

    return render(
        request,
        "shop/index.html",
        {
            "products": products
        }
    )


# ============================================================
# FAVOURITE
# ============================================================

@login_required
def favviewpage(request):

    fav = Favourite.objects.filter(
        user=request.user
    ).select_related('product')

    return render(
        request,
        "shop/fav.html",
        {
            "fav": fav
        }
    )


@login_required
def remove_fav(request, fid):

    item = get_object_or_404(
        Favourite,
        id=fid,
        user=request.user
    )

    item.delete()

    return redirect('favviewpage')


def fav_page(request):

    if request.headers.get(
        'x-requested-with'
    ) == 'XMLHttpRequest':

        if request.user.is_authenticated:

            data = json.load(request)

            product_id = data.get('pid')

            product_status = get_object_or_404(
                product,
                id=product_id
            )

            if Favourite.objects.filter(
                user=request.user,
                product=product_status
            ).exists():

                return JsonResponse({
                    'status':
                    'Product Already in Favourite'
                })

            Favourite.objects.create(
                user=request.user,
                product=product_status
            )

            return JsonResponse({
                'status':
                'Product Added to Favourite'
            })

        return JsonResponse({
            'status':
            'Login to Add Favorite'
        })

    return JsonResponse({
        'status':
        'Invalid Access'
    })


# ============================================================
# CART
# ============================================================

@login_required
def cart_page(request):

    cart_items = Cart.objects.filter(
        user=request.user
    ).select_related('product')

    return render(
        request,
        "shop/cart.html",
        {
            "cart": cart_items
        }
    )


@login_required
def remove_cart(request, cid):

    cartitem = get_object_or_404(
        Cart,
        id=cid,
        user=request.user
    )

    cartitem.delete()

    return redirect('cart')


# ============================================================
# ADD TO CART
# ============================================================

def add_to_cart(request):

    if request.headers.get(
        'x-requested-with'
    ) != 'XMLHttpRequest':

        return JsonResponse({
            'status':
            'Invalid Access'
        })

    if not request.user.is_authenticated:

        return JsonResponse({
            'status':
            'Login to Add Cart'
        })

    try:

        data = json.load(request)

        product_qty = int(
            data.get(
                'product_qty',
                1
            )
        )

        product_id = data.get('pid')

        selected_size = data.get(
            'size',
            'Free Size'
        )

    except (ValueError, TypeError, json.JSONDecodeError):

        return JsonResponse({
            'status':
            'Invalid Product Data'
        })

    product_status = get_object_or_404(
        product,
        id=product_id
    )

    if product_qty < 1:

        product_qty = 1

    if product_status.quantity < product_qty:

        return JsonResponse({
            'status':
            'Product Stock Not Available'
        })

    existing_cart = Cart.objects.filter(
        user=request.user,
        product=product_status,
        size=selected_size
    ).first()

    if existing_cart:

        return JsonResponse({
            'status':
            'Product with this size is already in Cart'
        })

    Cart.objects.create(
        user=request.user,
        product=product_status,
        product_qty=product_qty,
        size=selected_size
    )

    return JsonResponse({
        'status':
        'Product Added to Cart'
    })


# ============================================================
# BUY NOW
# ============================================================

@login_required
def buy_now(request, pid):

    product_item = get_object_or_404(
        product,
        id=pid,
        status=False
    )

    if product_item.quantity <= 0:

        messages.error(
            request,
            "This product is out of stock."
        )

        return redirect(
            'product_details',
            cname=product_item.category.name,
            pname=product_item.name
        )

    request.session['buy_now_product'] = product_item.id
    request.session['buy_now_quantity'] = 1
    request.session['buy_now_size'] = 'Free Size'

    return redirect(
        'buy_now_checkout'
    )


# ============================================================
# CHECKOUT - CART
# ============================================================

@login_required
def checkout(request):

    cart_items = Cart.objects.filter(
        user=request.user
    ).select_related('product')

    if not cart_items.exists():

        messages.warning(
            request,
            "Your cart is empty."
        )

        return redirect('cart')

    total_amount = sum(
        item.total_cost
        for item in cart_items
    )

    if request.method == 'POST':

        full_name = request.POST.get(
            'full_name'
        )

        phone = request.POST.get(
            'phone'
        )

        address = request.POST.get(
            'address'
        )

        city = request.POST.get(
            'city'
        )

        state = request.POST.get(
            'state'
        )

        pincode = request.POST.get(
            'pincode'
        )

        payment_method = request.POST.get(
            'payment_method',
            'COD'
        )

        if not full_name or not phone or not address:

            messages.error(
                request,
                "Please fill all required details."
            )

            return redirect('checkout')

        with transaction.atomic():

            order = Order.objects.create(

                user=request.user,

                full_name=full_name,

                phone=phone,

                address=address,

                city=city,

                state=state,

                pincode=pincode,

                payment_method=payment_method,

                payment_status="Pending",

                total_amount=total_amount,

                status="Order Placed",

                expected_delivery=
                    datetime.date.today()
                    + datetime.timedelta(days=5)
            )

            for item in cart_items:

                if item.product.quantity < item.product_qty:

                    messages.error(
                        request,
                        f"{item.product.name} is out of stock."
                    )

                    order.delete()

                    return redirect('cart')

                OrderItem.objects.create(

                    order=order,

                    product=item.product,

                    product_qty=item.product_qty,

                    size=item.size,

                    price=item.product.selling_price
                )

                item.product.quantity -= (
                    item.product_qty
                )

                item.product.save()

            cart_items.delete()

        return redirect(
            'order_success',
            order_id=order.id
        )

    return render(
        request,
        "shop/checkout.html",
        {
            "cart": cart_items,
            "total_amount": total_amount
        }
    )


# ============================================================
# ORDER SUCCESS
# ============================================================

@login_required
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(
        request,
        "shop/order_success.html",
        {
            "order": order
        }
    )


# ============================================================
# MY ORDERS
# ============================================================

@login_required
def my_orders(request):

    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related(
        'items__product'
    ).order_by(
        '-created_at'
    )

    return render(
        request,
        "shop/my_orders.html",
        {
            "orders": orders
        }
    )


# ============================================================
# LOGOUT
# ============================================================

def logout_page(request):

    if request.user.is_authenticated:

        logout(request)

        messages.success(
            request,
            "Logged out Successfully"
        )

    return redirect('/')


# ============================================================
# LOGIN
# ============================================================

def login_page(request):

    if request.user.is_authenticated:

        return redirect('/')

    if request.method == 'POST':

        name = request.POST.get(
            'username'
        )

        pwd = request.POST.get(
            'password'
        )

        user = authenticate(
            request,
            username=name,
            password=pwd
        )

        if user is not None:

            login(
                request,
                user
            )

            messages.success(
                request,
                "Logged in Successfully"
            )

            return redirect('/')

        messages.error(
            request,
            "Invalid User Name or Password"
        )

        return redirect('/login')

    return render(
        request,
        "shop/login.html"
    )


# ============================================================
# REGISTER
# ============================================================

def register(request):

    form = CustomUserForm()

    if request.method == 'POST':

        form = CustomUserForm(
            request.POST
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Registration Success You Can Login Now....!"
            )

            return redirect('/login')

    return render(
        request,
        "shop/register.html",
        {
            'form': form
        }
    )


# ============================================================
# COLLECTIONS
# ============================================================

def collections(request):

    categories = category.objects.filter(
        status=False
    )

    return render(
        request,
        "shop/collections.html",
        {
            "category": categories
        }
    )


def collectionsview(request, name):

    if category.objects.filter(
        name=name,
        status=False
    ).exists():

        products = product.objects.filter(
            category__name=name,
            status=False
        )

        return render(
            request,
            "shop/products/index.html",
            {
                "products": products,
                "category_name": name
            }
        )

    messages.warning(
        request,
        "No such category found"
    )

    return redirect(
        'collections'
    )


# ============================================================
# PRODUCT DETAILS
# ============================================================

def product_details(request, cname, pname):

    if not category.objects.filter(
        name=cname,
        status=False
    ).exists():

        messages.error(
            request,
            "No such category found"
        )

        return redirect(
            'collections'
        )

    products = product.objects.filter(
        name=pname,
        category__name=cname,
        status=False
    ).first()

    if not products:

        messages.error(
            request,
            "No such product found"
        )

        return redirect(
            'collections'
        )

    return render(
        request,
        "shop/products/product_details.html",
        {
            "products": products
        }
    )


# ============================================================
# BUY NOW CHECKOUT
# ============================================================

@login_required
def buy_now_checkout(request):

    product_id = request.session.get(
        'buy_now_product'
    )

    quantity = request.session.get(
        'buy_now_quantity',
        1
    )

    size = request.session.get(
        'buy_now_size',
        'Free Size'
    )

    if not product_id:

        messages.warning(
            request,
            "Please select a product first."
        )

        return redirect(
            'collections'
        )

    product_item = get_object_or_404(
        product,
        id=product_id,
        status=False
    )

    if product_item.quantity < quantity:

        messages.error(
            request,
            "Product stock is not available."
        )

        return redirect(
            'product_details',
            cname=product_item.category.name,
            pname=product_item.name
        )

    total_amount = (
        product_item.selling_price
        * quantity
    )

    if request.method == 'POST':

        full_name = request.POST.get(
            'full_name'
        )

        phone = request.POST.get(
            'phone'
        )

        address = request.POST.get(
            'address'
        )

        city = request.POST.get(
            'city'
        )

        state = request.POST.get(
            'state'
        )

        pincode = request.POST.get(
            'pincode'
        )

        payment_method = request.POST.get(
            'payment_method',
            'COD'
        )

        if not full_name or not phone or not address:

            messages.error(
                request,
                "Please fill all required details."
            )

            return redirect(
                'buy_now_checkout'
            )

        with transaction.atomic():

            order = Order.objects.create(

                user=request.user,

                full_name=full_name,

                phone=phone,

                address=address,

                city=city,

                state=state,

                pincode=pincode,

                payment_method=payment_method,

                payment_status="Pending",

                total_amount=total_amount,

                status="Order Placed",

                expected_delivery=
                    datetime.date.today()
                    + datetime.timedelta(days=5)
            )

            OrderItem.objects.create(

                order=order,

                product=product_item,

                product_qty=quantity,

                size=size,

                price=product_item.selling_price
            )

            product_item.quantity -= quantity

            product_item.save()

        request.session.pop(
            'buy_now_product',
            None
        )

        request.session.pop(
            'buy_now_quantity',
            None
        )

        request.session.pop(
            'buy_now_size',
            None
        )

        return redirect(
            'order_success',
            order_id=order.id
        )

    return render(
        request,
        "shop/buy_now_checkout.html",
        {
            "product": product_item,
            "quantity": quantity,
            "size": size,
            "total_amount": total_amount
        }
    )