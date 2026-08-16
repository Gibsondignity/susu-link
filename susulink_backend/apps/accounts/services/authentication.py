from django.contrib.auth import authenticate


def authenticate_user(phone_number, password):
    user = authenticate(phone_number=phone_number, password=password)
    if user is None:
        return None
    if not user.is_active:
        return None
    return user
