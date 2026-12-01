from decimal import Decimal, InvalidOperation

from allauth.socialaccount.providers.google.views import oauth2_login
from django.contrib import messages
from django.db.models import Avg, Count
from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.http import require_POST
from django.conf import settings
from django.http import Http404
from django.contrib.admin.views.decorators import staff_member_required

import json

from .authentication import get_google_app
from .models import *
from .views import *


@require_POST
def google_login(request):
    if get_google_app(request) is None:
        return render(
            request,
            "socialaccount/authentication_error.html",
            status=503,
        )
    return oauth2_login(request)


def catalog_products():
    return (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .annotate(catalog_rating=Avg("reviews__rating"))
        .order_by("-is_featured", "name", "pk")
    )


def home(request):
    return render(request, "index.html", {"products": catalog_products()[:8]})


def shop(request):
    return render(request, "shop.html", {"products": catalog_products()})


def wishlist(request):
    return render(request, "wishlist.html")


def order_success(request):
    return render(request, "order-success.html")


def product(request):
    return render(request, "product.html")


def dashboard(request):
    return render(request, "dashboard.html")


def contact(request):
    return render(request, "contact.html")


def checkout(request):
    return render(request, "checkout.html")


def cart(request):
    return render(request, "cart.html")


def blog(request):
    return render(request, "blog.html")


def article(request):
    return render(request, "article.html")


def account(request):
    return render(request, "account.html")


def about(request):
    return render(request, "about.html")


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category")
        .prefetch_related(
            "images",
            "features",
            "specifications",
            "reviews__user",
        )
        .annotate(
            average_rating=Avg("reviews__rating"),
            total_reviews=Count("reviews"),
        ),
        slug=slug,
        is_active=True,
    )

    related = catalog_products().filter(category=product.category).exclude(pk=product.pk)[:4]

    context = {
        "product": product,
        "related": related,
    }

    return render(request, "product.html", context)


def checkout(request):
    if request.method == "GET":
        return render(request, "checkout.html")

    provider=request.POST.get("payment")

    if provider not in ("payme", "click"):
        messages.error(request, "To'lov turini tanlang")
        return redirect("checkout")

    try:
        cart=json.loads(request.POST.get("cart", "[]"))

        if not isinstance(cart, list) or not 1 <= len(cart) <=50:
            raise ValueError("Savat bo'sh yoki noto'g'ri")

        subtotal=Decimal("0.00")
        items=[]

        for entry in cart:
            product_id=int(entry['id'])
            qty=int(entry['qty'])

            product=Product.objects.get(
                pk=product_id,
                is_active=True
            )

            if qty < 1 or qty > product.stock:
                raise ValueError("Mahsulot soni notog'ri")

            subtotal+=product.price * qty

            items.append({
                'product_id' : product.pk,
                'name' : product.name,
                'quantity' : qty,
                'price' : str(product.price),
            })

        discount=(
            Decimal("0.10")
            if request.POST.get("promo") == "PHLOX10"
            else Decimal("0")
        )

        shipping=(
            Decimal("0")
            if subtotal >= Decimal("500")
            else Decimal("15")
        )

        total=subtotal * (1-discount) + shipping
        total=total.quantize(Decimal("0.01"))

        if total <=0:
            raise ValueError("Summa notog'ri")

    except(ValueError, KeyError, TypeError,InvalidOperation, Product.DoesNotExist):
        messages.error(request, "Savatni qayta tekshiring nmadir xato ketti !!")
        return redirect("cart")
    
    order=Order.objects.create(
        full_name=(
            request.POST.get("first", "").strip() + " " +
            request.POST.get("last", "").strip()
        ).strip()[:200],
        email=request.POST.get("email","").strip(),
        amount=total,
        items=items,
        provider=provider,
        status="pending"
        )

    return redirect("payment_demo", order_id=order.id)

@staff_member_required
def payment_demo(request, order_id):
    if not settings.DEBUG:
        raise Http404


    order=get_object_or_404(Order, pk=order_id)
    return render(request, "payment_demo.html",{
        "order" : order
    })

@require_POST
@staff_member_required
def payment_demo_complete(request, order_id):
    if not settings.DEBUG:
        raise Http404

    order=get_object_or_404(Order, pk=order_id)
    decision=require_POST.get('decision')

    if order.status == "pending":
        if decision == "success":
            order.status == "paid"
        elif decision == "cancel":
            order.status == "failed"
        else:
            return redirect("payment_demo", order_id=order_id)

        order.save(update_fields=["status"])

    return redirect('payment_demo', order_id=order_id)