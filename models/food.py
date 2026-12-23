from database import get_db

class FoodModel:
    @staticmethod
    def get_all(category=None, available_only=False, search=None):
        db = get_db()
        cursor = db.cursor()
        query = "SELECT * FROM foods WHERE 1=1"
        params = []

        if category and category.lower() != "all":
            query += " AND category = ?"
            params.append(category)

        if available_only:
            query += " AND available = 1"

        if search:
            query += " AND (name LIKE ? OR description LIKE ?)"
            term = f"%{search.strip()}%"
            params.extend([term, term])

        query += " ORDER BY category ASC, name ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(food_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM foods WHERE id = ?", (food_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_categories():
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT DISTINCT category FROM foods ORDER BY category ASC")
        rows = cursor.fetchall()
        return [row["category"] for row in rows]

    @staticmethod
    def get_popular(limit=6):
        """Get popular foods (or fallback to top foods with available=1)."""
        db = get_db()
        cursor = db.cursor()
        # Join with order items to find top ordered, or fall back to high priority items
        cursor.execute("""
            SELECT f.*, COALESCE(SUM(oi.quantity), 0) as total_ordered
            FROM foods f
            LEFT JOIN order_items oi ON f.id = oi.food_id
            WHERE f.available = 1
            GROUP BY f.id
            ORDER BY total_ordered DESC, f.id ASC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def create(name, description, price, category, image="default_food.svg", available=1):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO foods (name, description, price, category, image, available)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name.strip(), description.strip() if description else "", float(price), category.strip(), image, int(available)))
        db.commit()
        return cursor.lastrowid

    @staticmethod
    def update(food_id, name, description, price, category, image=None, available=1):
        db = get_db()
        cursor = db.cursor()
        if image:
            cursor.execute("""
                UPDATE foods
                SET name = ?, description = ?, price = ?, category = ?, image = ?, available = ?
                WHERE id = ?
            """, (name.strip(), description.strip() if description else "", float(price), category.strip(), image, int(available), food_id))
        else:
            cursor.execute("""
                UPDATE foods
                SET name = ?, description = ?, price = ?, category = ?, available = ?
                WHERE id = ?
            """, (name.strip(), description.strip() if description else "", float(price), category.strip(), int(available), food_id))
        db.commit()
        return cursor.rowcount > 0

    @staticmethod
    def toggle_availability(food_id):
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT available FROM foods WHERE id = ?", (food_id,))
        row = cursor.fetchone()
        if not row:
            return None
        new_status = 0 if row["available"] == 1 else 1
        cursor.execute("UPDATE foods SET available = ? WHERE id = ?", (new_status, food_id))
        db.commit()
        return new_status

    @staticmethod
    def delete(food_id):
        db = get_db()
        cursor = db.cursor()
        # Check if food is in any order items
        cursor.execute("SELECT COUNT(*) as cnt FROM order_items WHERE food_id = ?", (food_id,))
        row = cursor.fetchone()
        if row and row["cnt"] > 0:
            # Cannot hard delete due to order history; mark as unavailable instead
            cursor.execute("UPDATE foods SET available = 0 WHERE id = ?", (food_id,))
            db.commit()
            return "deactivated"
        else:
            cursor.execute("DELETE FROM foods WHERE id = ?", (food_id,))
            db.commit()
            return "deleted"
