# Nima o'zgardi (Phlox_dokon -> tuzatilgan versiya)

## Ishga tushirish (loyiha papkangizga nusxalagandan keyin)
    python manage.py migrate          # yangi jadvallar: Order, OrderItem, ContactMessage, NewsletterSubscriber
    python manage.py runserver
.env, db.sqlite3 va media/ papkangiz o'zgarmagan (zipda yo'q). Mavjud mahsulotlaringiz saqlanadi.

## Review (sharh) xatolari
- forms.py: `.stip()` -> `.strip()`; `"row"` -> `"rows"`
- views.py add_review: `Product.objects.filter(product=...)` noto'g'ri edi -> `ProductReview.objects...`;
  takroriy sharhda `redirect` yo'q edi (baribir saqlanardi)
- models.py: `Product.get_absolute_url()` yo'q edi (sharh saqlangach xato berardi); bir user = bir sharh (UniqueConstraint)
- `from .models import *` / `from .forms import *` olib tashlandi (aniq importlar)

## Yangi: haqiqiy buyurtma tizimi
- models.py: Order, OrderItem, ContactMessage, NewsletterSubscriber
- views.py: checkout (narx/zaxira FAQAT bazadan, promo va yetkazish serverda), order_success, account (buyurtmalar),
  contact, newsletter, faq/privacy/terms, dashboard faqat staff uchun; buyurtma emaili (mijozga + do'kon egasiga)
- forms.py: CheckoutForm, ContactForm
- urls.py: newsletter/, faq/, privacy/, terms/
- templates: checkout.html, order-success.html, contact.html, partials/_footer.html (demo rejimi o'chirildi), base.html (css v=3)

## Admin panel
- templates/admin/base_site.html, templates/admin/phlox_index.html, static/assets/css/phlox-admin.css  (do'kon dizayni, dark rejim ham)
- admin.py: statistika kartochkalari, buyurtma statuslari (bekor qilinsa zaxira qaytadi), mahsulot rasmi, CSV eksport

## Xavfsizlik
- settings.py: SECRET_KEY / DEBUG / ALLOWED_HOSTS / email .env dan; DEBUG=0 da HTTPS cookie va haqiqiy kalit majburiy
- .env.example yangilandi

## Testlar
- shop/tests.py: 19 -> 40 ta test (hammasi o'tadi); testlar media/ papkangizni ifloslantirmaydi
