from django.contrib.auth.password_validation import validate_password

from apps.accounts.models import User


def register_user(phone_number, email, first_name, last_name, password):
    if not phone_number:
        raise ValueError("Phone number is required.")
    if not password:
        raise ValueError("Password is required.")

    validate_password(password)

    if User.objects.filter(phone_number=phone_number).exists():
        raise ValueError("An account with this phone number already exists.")

    if email and User.objects.filter(email=email).exists():
        raise ValueError("An account with this email already exists.")

    user = User.objects.create_user(
        phone_number=phone_number,
        email=email,
        first_name=first_name,
        last_name=last_name,
        password=password,
    )
    return user
