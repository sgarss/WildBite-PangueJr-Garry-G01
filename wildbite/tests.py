import os
from unittest import mock

from django.conf import settings
from django.db import DatabaseError
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse
from django.views.defaults import server_error

from accounts.tests import make_student
from wildbite.settings import env_list


# Tests always run with DEBUG off, like the real site
class ErrorPageTests(TestCase):
    def test_debug_is_off_in_tests(self):
        self.assertFalse(settings.DEBUG)

    def test_unknown_url_shows_custom_404(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Page not found", status_code=404)
        self.assertNotContains(response, "Traceback", status_code=404)

    def test_missing_order_shows_custom_404(self):
        self.client.force_login(make_student())
        response = self.client.get(reverse("orders:detail", args=[99999]))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Go to my dashboard", status_code=404)

    def test_server_error_shows_custom_500(self):
        response = server_error(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Something went wrong", response.content)
        self.assertNotIn(b"Traceback", response.content)

    def test_missing_csrf_token_shows_friendly_page(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(reverse("accounts:login"), {"username": "a@cit.edu", "password": "x"})
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "This form has expired", status_code=403)


class ProductionSettingsTests(TestCase):
    def test_whitenoise_comes_after_security_middleware(self):
        index = settings.MIDDLEWARE.index("django.middleware.security.SecurityMiddleware")
        self.assertEqual(settings.MIDDLEWARE[index + 1], "whitenoise.middleware.WhiteNoiseMiddleware")

    def test_static_root_is_set(self):
        self.assertTrue(settings.STATIC_ROOT)

    def test_css_loads_with_debug_off(self):
        response = self.client.get("/static/css/style.css")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/css"))

    def test_database_works_with_transaction_pooler(self):
        database = settings.DATABASES["default"]
        self.assertTrue(database["DISABLE_SERVER_SIDE_CURSORS"])
        self.assertIsNone(database["OPTIONS"]["prepare_threshold"])

    def test_env_list_splits_commas(self):
        with mock.patch.dict(os.environ, {"TEST_LIST": " a.com, ,b.com "}):
            self.assertEqual(env_list("TEST_LIST"), ["a.com", "b.com"])
        self.assertEqual(env_list("MISSING_TEST_LIST", "x,y"), ["x", "y"])


class HealthPageTests(TestCase):
    def test_health_works_without_login(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
        self.assertIn("no-cache", response["Cache-Control"])

    def test_health_shows_503_when_database_fails(self):
        with mock.patch("wildbite.views.Category.objects.exists", side_effect=DatabaseError("secret details")):
            response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b"database unavailable")

    def test_health_only_allows_get_and_head(self):
        self.assertEqual(self.client.head(reverse("health")).status_code, 200)
        self.assertEqual(self.client.post(reverse("health")).status_code, 405)
