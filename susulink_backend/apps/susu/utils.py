import random
import string


def generate_room_code(length=7):
    letters = "".join(random.choices(string.ascii_uppercase, k=3))
    digits = "".join(random.choices(string.digits, k=4))
    return f"{letters}-{digits}"


def generate_unique_room_code():
    from apps.susu.models.room import SusuRoom
    code = generate_room_code()
    while SusuRoom.objects.filter(room_code=code).exists():
        code = generate_room_code()
    return code
