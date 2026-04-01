import re

def validate_username(username):
    if not username or len(username) < 4 or len(username) > 20:
        return False
    return re.match(r'^[A-Za-z0-9_]+$', username) is not None

def validate_password(password):
    if not password or len(password) < 6:
        return False
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_letter and has_digit
