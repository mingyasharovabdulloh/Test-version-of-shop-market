from decimal import Decimal
from html.parser import HTMLParser

from django.conf import settings
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import Client, TestCase
from django.urls import reverse
from django.utils.translation import override

from .models import Category, Product, ProductReview


class LanguageFormParser(HTMLParser):
    """Read the rendered form contract without depending on its presentation."""

    def __init__(self):
        super().__init__()
        self.html_language = None
        self.forms = []
        self.stack = []
        self.has_nested_forms = False
        self.products = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-product" in attrs or "data-product-page" in attrs:
            self.products.append(attrs)
        if tag == "html":
            self.html_language = attrs.get("lang")
        elif tag == "form":
            self.has_nested_forms |= bool(self.stack)
            form = {"attrs": attrs, "controls": []}
            self.forms.append(form)
            self.stack.append(form)
        elif self.stack and tag in {"input", "button", "select"}:
            self.stack[-1]["controls"].append(attrs)

    def handle_endtag(self, tag):
        if tag == "form" and self.stack:
            self.stack.pop()


class LanguageSelectionTests(TestCase):
    translations = {
        "uz": ("Shunaqa", "eshtiladi wow", "Bosh sahifa"),
        "ru": ("Звук, который", "вас трогает", "Главная"),
        "en": ("Sound that", "moves you.", "Home"),
    }

    def language_form(self, response):
        parser = LanguageFormParser()
        parser.feed(response.content.decode())
        self.assertFalse(parser.has_nested_forms)
        forms = [
            form for form in parser.forms
            if form["attrs"].get("action") == reverse("set_language")
        ]
        self.assertEqual(len(forms), 1)
        form = forms[0]
        self.assertEqual(form["attrs"].get("method", "").lower(), "post")
        self.assertNotEqual(form["attrs"].get("data-demo"), "true")
        return parser, form

    def test_each_language_is_saved_and_used_on_subsequent_pages(self):
        destination = reverse("shop") + "?q=studio&page=2&sort=price"
        for language, translated_text in self.translations.items():
            with self.subTest(language=language):
                client = Client()
                response = client.post(
                    reverse("set_language"),
                    {"language": language, "next": destination},
                )
                self.assertRedirects(response, destination, fetch_redirect_response=False)
                self.assertEqual(
                    client.cookies[settings.LANGUAGE_COOKIE_NAME].value, language
                )

                response = client.get(reverse("home"))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["Content-Language"], language)
                parser, form = self.language_form(response)
                self.assertEqual(parser.html_language, language)
                for text in translated_text:
                    self.assertContains(response, text)
                choices = {
                    control.get("value"): control
                    for control in form["controls"]
                    if control.get("name") == "language"
                }
                self.assertEqual(set(choices), {code for code, _ in settings.LANGUAGES})
                active = [
                    code for code, control in choices.items()
                    if control.get("aria-current") == "true"
                ]
                self.assertEqual(active, [language])

                response = client.get(destination)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["Content-Language"], language)
                parser, form = self.language_form(response)
                self.assertEqual(parser.html_language, language)
                fields = {
                    control.get("name"): control.get("value")
                    for control in form["controls"]
                }
                self.assertEqual(fields["next"], destination)

    def test_language_change_requires_and_accepts_the_rendered_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("set_language"), {"language": "ru", "next": "/"})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, client.cookies)

        response = client.get(reverse("home"))
        _, form = self.language_form(response)
        fields = {
            control.get("name"): control.get("value")
            for control in form["controls"]
        }
        self.assertTrue(fields.get("csrfmiddlewaretoken"))
        response = client.post(
            form["attrs"]["action"],
            {
                "csrfmiddlewaretoken": fields["csrfmiddlewaretoken"],
                "language": "ru",
                "next": fields["next"],
            },
        )
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertEqual(client.cookies[settings.LANGUAGE_COOKIE_NAME].value, "ru")

    def test_language_form_remains_independent_on_authentication_pages(self):
        for page in ("login", "register"):
            with self.subTest(page=page):
                destination = reverse(page) + "?next=%2Faccount%2F"
                response = self.client.get(destination)
                self.assertEqual(response.status_code, 200)
                _, form = self.language_form(response)
                fields = {
                    control.get("name"): control.get("value")
                    for control in form["controls"]
                }
                self.assertTrue(fields.get("csrfmiddlewaretoken"))
                self.assertEqual(fields["next"], destination)
                self.assertFalse(
                    fields.keys() & {"email", "login", "password", "password1", "password2"}
                )

    def test_product_numbers_remain_readable_by_javascript_after_switching_language(self):
        category = Category.objects.create(name="Audio", slug="audio")
        product = Product.objects.create(
            category=category,
            name="Fractional price headphones",
            slug="fractional-price-headphones",
            price=Decimal("1499.95"),
            stock=1234,
        )
        reviewer = get_user_model().objects.create_user(username="reviewer")
        for rating in (4, 5):
            ProductReview.objects.create(product=product, user=reviewer, rating=rating)

        for language in self.translations:
            self.client.post(reverse("set_language"), {"language": language})
            for page in (
                reverse("home"),
                reverse("shop"),
                reverse("product_detail", args=[product.slug]),
            ):
                with self.subTest(language=language, page=page):
                    response = self.client.get(page)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.headers["Content-Language"], language)
                    parser = LanguageFormParser()
                    parser.feed(response.content.decode())
                    rendered = [
                        item for item in parser.products
                        if item.get("data-id") == f"product-{product.pk}"
                    ]
                    self.assertTrue(rendered)
                    for item in rendered:
                        self.assertEqual(item["data-price"], "1499.95")
                        self.assertEqual(item["data-rating"], "4.5")
                        self.assertEqual(item["data-stock"], "1234")

            with self.subTest(language=language, page="fallback card"), override(language):
                parser = LanguageFormParser()
                parser.feed(render_to_string("partials/_product_card.html", {
                    "id": 1234,
                    "name": "Fallback headphones",
                    "price": Decimal("1499.95"),
                    "stock": 1234,
                    "rating": Decimal("4.5"),
                }))
                self.assertEqual(len(parser.products), 1)
                item = parser.products[0]
                self.assertEqual(item["data-id"], "1234")
                self.assertEqual(item["data-price"], "1499.95")
                self.assertEqual(item["data-rating"], "4.5")
                self.assertEqual(item["data-stock"], "1234")
