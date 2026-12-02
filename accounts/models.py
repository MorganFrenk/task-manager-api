from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """Application user.

    A project-owned user model from the start keeps the schema open to
    changes without migrating away from `auth.User` later.
    """

    email = models.EmailField("email address")

    class Meta(AbstractUser.Meta):
        constraints = [
            # Emails differing only in case belong to the same mailbox.
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
                violation_error_message="A user with this email already exists.",
            ),
        ]

    def __str__(self) -> str:
        return self.username
