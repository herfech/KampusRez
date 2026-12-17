import re

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import User


@override_settings(ALLOWED_EMAIL_DOMAINS=["gumushane.edu.tr"])
class RegisterTests(TestCase):
    def data(self, email):
        return {
            "first_name": "Ayşe", "last_name": "Yılmaz", "email": email, "school_number": "2411081500",
            "password1": "GucluSifre.2026", "password2": "GucluSifre.2026",
        }

    def test_institutional_email_registers_as_student(self):
        response = self.client.post(reverse("accounts:register"), self.data("Ayse@ogr.gumushane.edu.tr"))
        self.assertRedirects(response, reverse("spaces:list"))
        user = User.objects.get()
        self.assertEqual(user.username, "ayse@ogr.gumushane.edu.tr")
        self.assertEqual(user.role, User.Role.STUDENT)

    def test_external_email_is_rejected(self):
        response = self.client.post(reverse("accounts:register"), self.data("ayse@gmail.com"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_login_with_email(self):
        User.objects.create_user(username="ali@gumushane.edu.tr", password="GucluSifre.2026")
        response = self.client.post(
            reverse("accounts:login"), {"username": "Ali@gumushane.edu.tr", "password": "GucluSifre.2026"}
        )
        self.assertRedirects(response, reverse("spaces:list"))

    @override_settings(ALLOWED_EMAIL_DOMAINS=[])
    def test_empty_domain_list_accepts_any_email(self):

        response = self.client.post(reverse("accounts:register"), self.data("ayse@gmail.com"))
        self.assertRedirects(response, reverse("spaces:list"))

    def test_login_with_mixed_case_username(self):
        User.objects.create_superuser(username="KampusRez", email="a@b.com", password="GucluSifre.2026")
        response = self.client.post(
            reverse("accounts:login"), {"username": "KampusRez", "password": "GucluSifre.2026"}
        )
        self.assertRedirects(response, reverse("spaces:list"))


class LanguageTests(TestCase):
    def test_page_is_turkish_even_with_spanish_browser(self):
        response = self.client.get(reverse("accounts:register"), HTTP_ACCEPT_LANGUAGE="es")
        self.assertContains(response, "Parola")
        self.assertNotContains(response, "Contraseña")


class ProfileAndPasswordTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ayse@gumushane.edu.tr", email="ayse@gumushane.edu.tr",
            password="EskiParola.2026", first_name="Ayşe", last_name="Yılmaz",
        )

    def test_profile_requires_login(self):
        url = reverse("accounts:profile")
        self.assertRedirects(self.client.get(url), f"{reverse('accounts:login')}?next={url}")

    def test_profile_shows_user(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, "Ayşe Yılmaz")

    def test_profile_edit(self):
        self.client.force_login(self.user)
        self.client.post(reverse("accounts:profile_edit"), {
            "first_name": "Ayşe", "last_name": "Demir", "school_number": "2411081599",
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_name, "Demir")
        self.assertEqual(self.user.school_number, "2411081599")

    def test_profile_edit_cannot_change_role(self):
        self.client.force_login(self.user)
        self.client.post(reverse("accounts:profile_edit"), {
            "first_name": "Ayşe", "last_name": "Yılmaz", "role": "admin",
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.STUDENT)

    def test_password_change(self):
        self.client.force_login(self.user)
        self.client.post(reverse("accounts:password_change"), {
            "old_password": "EskiParola.2026",
            "new_password1": "YeniParola.2026", "new_password2": "YeniParola.2026",
        })
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("YeniParola.2026"))

    def test_password_reset_full_flow(self):
        self.client.post(reverse("accounts:password_reset"), {"email": "ayse@gumushane.edu.tr"})
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"https?://[^/]+(/\S+)", mail.outbox[0].body).group(1)

        response = self.client.get(link, follow=True)  # TR: token -> set-password adresine yönlenir
        self.assertContains(response, "Yeni Parola Belirleyin")
        self.client.post(response.redirect_chain[-1][0], {
            "new_password1": "YeniParola.2026", "new_password2": "YeniParola.2026",
        })
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("YeniParola.2026"))
        response = self.client.get(link, follow=True)
        self.assertContains(response, "Bağlantı geçersiz")

    def test_password_reset_unknown_email_sends_nothing(self):
        response = self.client.post(reverse("accounts:password_reset"), {"email": "yok@gumushane.edu.tr"})
        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)
