from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Application user.

    A project-owned user model from the start keeps the schema open to
    changes without migrating away from `auth.User` later.
    """

    email = models.EmailField("email address", unique=True)

    def __str__(self) -> str:
        return self.username
