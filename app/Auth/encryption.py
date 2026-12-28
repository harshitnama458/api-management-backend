import bcrypt

def encrypt_password(password : str):
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password.encode("utf-8"),salt).decode("utf-8")
    return hashed_password

def verify_password(hashed_password : str , password : str):
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed_password.encode("utf-8")
        )