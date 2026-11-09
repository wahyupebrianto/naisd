from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash
from db import execute, query, generate_id

def register(username, password):
    if query("SELECT id FROM users WHERE username=%s", (username,), one=True):
        return False
    # ID sekarang di-generate manual
    execute("INSERT INTO users(id, username, password_hash) VALUES(%s, %s, %s)",
            (generate_id(), username, generate_password_hash(password)))
    return True

def login(username, password):
    u = query("SELECT * FROM users WHERE username=%s", (username,), one=True)
    if u and check_password_hash(u["password_hash"], password):
        return create_access_token(identity=str(u["id"]), additional_claims={"role": u["role"]})
    return None