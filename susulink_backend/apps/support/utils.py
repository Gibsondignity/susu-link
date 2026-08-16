import uuid


def generate_support_reference():
    raw = uuid.uuid4().hex[:6].upper()
    return f"SUP-{raw}"
