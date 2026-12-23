from database import get_db

class CustomerModel:
    @staticmethod
    def get_by_id(customer_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM customers WHERE id = ?", (customer_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_phone(phone):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM customers WHERE phone = ?", (phone.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def create_or_update(name, phone, address, email=None):
        """Create a new customer or update address/name if phone exists."""
        db = get_db()
        cursor = db.cursor()
        clean_phone = phone.strip()
        cursor.execute("SELECT id FROM customers WHERE phone = ?", (clean_phone,))
        row = cursor.fetchone()

        if row:
            customer_id = row["id"]
            cursor.execute("""
                UPDATE customers
                SET name = ?, address = ?, email = ?
                WHERE id = ?
            """, (name.strip(), address.strip(), email.strip() if email else None, customer_id))
            db.commit()
            return customer_id
        else:
            cursor.execute("""
                INSERT INTO customers (name, phone, email, address)
                VALUES (?, ?, ?, ?)
            """, (name.strip(), clean_phone, email.strip() if email else None, address.strip()))
            db.commit()
            return cursor.lastrowid

    @staticmethod
    def get_all():
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM customers ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
