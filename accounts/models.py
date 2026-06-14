import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Utilisateur étendu avec numéro de compte bancaire."""

    class Role(models.TextChoices):
        CLIENT = 'CLIENT', 'Client'
        ADMIN = 'ADMIN', 'Administrateur'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CLIENT)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}>"

    @property
    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_staff


class BankAccount(models.Model):
    """Compte bancaire lié à un utilisateur."""

    class AccountType(models.TextChoices):
        COURANT = 'COURANT', 'Compte Courant'
        EPARGNE = 'EPARGNE', 'Compte Épargne'

    class Status(models.TextChoices):
        ACTIF = 'ACTIF', 'Actif'
        SUSPENDU = 'SUSPENDU', 'Suspendu'
        FERME = 'FERME', 'Fermé'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='accounts')
    account_number = models.CharField(max_length=20, unique=True, editable=False)
    account_type = models.CharField(max_length=10, choices=AccountType.choices, default=AccountType.COURANT)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIF)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Compte Bancaire'
        verbose_name_plural = 'Comptes Bancaires'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.account_number:
            import random
            self.account_number = 'CM' + ''.join([str(random.randint(0, 9)) for _ in range(12)])
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.account_number} — {self.user.get_full_name()} ({self.balance} XAF)"
