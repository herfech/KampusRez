from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Öğrenci"
        ACADEMIC = "academic", "Akademik Personel"
        ADMIN = "admin", "Yönetici"

    role = models.CharField("Rol", max_length=20, choices=Role.choices, default=Role.STUDENT)
    school_number = models.CharField("Öğrenci / Personel No", max_length=20, blank=True)

    no_show_count = models.PositiveIntegerField("Gelmeme sayısı", default=0)
    restricted_until = models.DateTimeField("Kısıtlama bitişi", null=True, blank=True)

    class Meta:
        verbose_name = "Kullanıcı"
        verbose_name_plural = "Kullanıcılar"

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    @property
    def can_manage_reservations(self):
        return self.is_authenticated and (self.is_admin_role or self.is_superuser)

    @property
    def is_restricted(self):
        return bool(self.restricted_until and self.restricted_until > timezone.now())
