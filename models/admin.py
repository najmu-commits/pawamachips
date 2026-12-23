from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db

class AdminModel:
    @staticmethod
    def get_by_id(admin_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM admins WHERE id = ?", (admin_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_username(username):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM admins WHERE username = ?", (username.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def verify_password(stored_hash, password):
        if not stored_hash or not password:
            return False
        return check_password_hash(stored_hash, password)

    @staticmethod
    def create_admin(username, password):
        db = get_db()
        cursor = db.cursor()
        password_hash = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (username.strip(), password_hash)
        )
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update_password(admin_id, new_password):
        db = get_db()
        cursor = db.cursor()
        password_hash = generate_password_hash(new_password)
        cursor.execute(
            "UPDATE admins SET password_hash = ? WHERE id = ?",
            (password_hash, admin_id)
        )
        db.commit()
        return cursor.rowcount > 0
