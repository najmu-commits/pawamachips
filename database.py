import os
import sqlite3
import ssl
from urllib.parse import urlparse, unquote
from flask import g, current_app
from config import Config

# Optional PyMySQL import
try:
    import pymysql
    import pymysql.cursors
    PYMYSQL_AVAILABLE = True
except ImportError:
    PYMYSQL_AVAILABLE = False


class MySQLCursorWrapper:
    """
    Transparent wrapper for PyMySQL cursor that adapts SQLite-style parameter
    placeholders ('?') to MySQL-style ('%s') and ensures dictionary-like row access.
    """
    def __init__(self, raw_cursor):
        self._cursor = raw_cursor

    def execute(self, query, params=None):
        if params is not None:
            # Convert SQLite '?' placeholders to MySQL '%s' placeholders
            adapted_query = query.replace("?", "%s")
            if isinstance(params, (list, tuple)):
                return self._cursor.execute(adapted_query, params)
            return self._cursor.execute(adapted_query, (params,))
        return self._cursor.execute(query)

    def executemany(self, query, seq_of_params):
        adapted_query = query.replace("?", "%s")
        return self._cursor.executemany(adapted_query, seq_of_params)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def fetchmany(self, size=None):
        return self._cursor.fetchmany(size)

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    @property
    def rowcount(self):
        return self._cursor.rowcount

    @property
    def description(self):
        return self._cursor.description

    def close(self):
        return self._cursor.close()

    def __iter__(self):
        return iter(self._cursor)

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class MySQLConnectionWrapper:
    """
    Connection wrapper that provides DictCursor instances wrapped by MySQLCursorWrapper,
    giving the exact same dictionary-style rows and commit/close API as sqlite3.Row.
    """
    def __init__(self, raw_conn):
        self._conn = raw_conn

    def cursor(self):
        raw_cur = self._conn.cursor(pymysql.cursors.DictCursor)
        return MySQLCursorWrapper(raw_cur)

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        return self._conn.close()

    def ping(self):
        return self._conn.ping()

    def __getattr__(self, name):
        return getattr(self._conn, name)


def _get_mysql_connection_params():
    """Extract MySQL connection parameters from Config (supports URI or discrete keys)."""
    if Config.MYSQL_URI:
        parsed = urlparse(Config.MYSQL_URI)
        host = parsed.hostname
        port = parsed.port or 3306
        user = unquote(parsed.username) if parsed.username else "avnadmin"
        password = unquote(parsed.password) if parsed.password else ""
        db_name = parsed.path.lstrip("/") or "defaultdb"
    else:
        host = Config.MYSQL_HOST
        port = Config.MYSQL_PORT
        user = Config.MYSQL_USER
        password = Config.MYSQL_PASSWORD
        db_name = Config.MYSQL_DB

    # Setup SSL (Aiven MySQL requires SSL mode)
    ssl_ctx = ssl.create_default_context()
    if Config.MYSQL_SSL_CA and os.path.exists(Config.MYSQL_SSL_CA):
        ssl_ctx.load_verify_locations(cafile=Config.MYSQL_SSL_CA)
    else:
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": db_name,
        "ssl": ssl_ctx,
        "charset": "utf8mb4",
        "connect_timeout": 15,
        "autocommit": False
    }


def connect_mysql():
    """Establish and return an SSL-secured connection to Aiven MySQL."""
    if not PYMYSQL_AVAILABLE:
        raise RuntimeError("PyMySQL is not installed. Please run 'pip install pymysql cryptography'.")

    params = _get_mysql_connection_params()
    raw_conn = pymysql.connect(**params)
    return MySQLConnectionWrapper(raw_conn)


def get_db():
    """Get or establish database connection (Aiven MySQL or SQLite) for current request context."""
    if Config.USE_MYSQL:
        if "db" not in g:
            g.db = connect_mysql()
        else:
            try:
                g.db.ping()
            except Exception:
                g.db = connect_mysql()
        return g.db
    else:
        if "db" not in g:
            db_path = current_app.config.get("DATABASE_PATH", Config.DATABASE_PATH)
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            g.db = sqlite3.connect(db_path)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON;")
        return g.db


def close_db(e=None):
    """Close the database connection at the end of the request context."""
    db = g.pop("db", None)
    if db is not None:
        try:
            db.close()
        except Exception:
            pass


def get_direct_db_connection(db_path=None):
    """Direct database connection helper for scripts, migrations, and CLI outside request context."""
    if Config.USE_MYSQL:
        return connect_mysql()
    else:
        if db_path is None:
            db_path = Config.DATABASE_PATH
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn


def init_db(db_path=None):
    """Initialize database tables according to PAWA MACHIPS schema specification."""
    if Config.USE_MYSQL:
        _init_mysql_db()
    else:
        _init_sqlite_db(db_path)


def _init_mysql_db():
    """Initialize MySQL tables on Aiven with UTF8MB4 and InnoDB constraints."""
    conn = get_direct_db_connection()
    cursor = conn.cursor()

    # 1. admins table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # 2. foods table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            description TEXT,
            price DOUBLE NOT NULL DEFAULT 0.0,
            category VARCHAR(100) NOT NULL,
            image VARCHAR(255) DEFAULT 'default_food.svg',
            available TINYINT(1) DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # 3. customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            phone VARCHAR(50) NOT NULL,
            email VARCHAR(150),
            address TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # 4. orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_number VARCHAR(50) UNIQUE NOT NULL,
            customer_id INT NOT NULL,
            total_amount DOUBLE NOT NULL DEFAULT 0.0,
            status VARCHAR(50) NOT NULL DEFAULT 'Pending',
            payment_method VARCHAR(50) DEFAULT 'Cash',
            payment_status VARCHAR(50) DEFAULT 'Pending',
            transaction_id VARCHAR(100),
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # 5. order_items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id INT NOT NULL,
            food_id INT NOT NULL,
            quantity INT NOT NULL DEFAULT 1,
            price DOUBLE NOT NULL DEFAULT 0.0,
            subtotal DOUBLE NOT NULL DEFAULT 0.0,
            CONSTRAINT fk_order_items_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
            CONSTRAINT fk_order_items_food FOREIGN KEY (food_id) REFERENCES foods (id) ON DELETE RESTRICT
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # 6. sms_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sms_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id INT NULL,
            recipient_phone VARCHAR(50) NOT NULL,
            message TEXT NOT NULL,
            status VARCHAR(255) DEFAULT 'Sent',
            provider VARCHAR(255) DEFAULT 'Simulator',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_sms_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)

    # Column verification / migration for existing tables
    cursor.execute("SHOW COLUMNS FROM orders;")
    existing_order_cols = [row["Field"] for row in cursor.fetchall()]
    if "payment_method" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_method VARCHAR(50) DEFAULT 'Cash';")
    if "payment_status" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_status VARCHAR(50) DEFAULT 'Pending';")
    if "transaction_id" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN transaction_id VARCHAR(100);")

    # Indexes for performance
    indexes = [
        ("idx_orders_number", "orders", "(order_number)"),
        ("idx_orders_customer", "orders", "(customer_id)"),
        ("idx_customers_phone", "customers", "(phone)"),
        ("idx_foods_category", "foods", "(category)"),
        ("idx_order_items_order", "order_items", "(order_id)"),
        ("idx_sms_order", "sms_logs", "(order_id)"),
        ("idx_sms_phone", "sms_logs", "(recipient_phone)"),
    ]
    for idx_name, tbl, cols in indexes:
        try:
            cursor.execute(f"CREATE INDEX {idx_name} ON {tbl} {cols};")
        except Exception:
            pass  # Index already exists

    conn.commit()
    conn.close()
    print("Aiven MySQL database tables successfully initialized.")


def _init_sqlite_db(db_path=None):
    """Initialize SQLite database for local development and unit tests."""
    conn = get_direct_db_connection(db_path)
    cursor = conn.cursor()

    # 1. admins table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. foods table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            image TEXT,
            available INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 3. customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            address TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 4. orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            customer_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            payment_method TEXT DEFAULT 'Cash',
            payment_status TEXT DEFAULT 'Pending',
            transaction_id TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers (id) ON DELETE CASCADE
        );
    """)

    # 5. order_items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            food_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
            FOREIGN KEY (food_id) REFERENCES foods (id) ON DELETE RESTRICT
        );
    """)

    # 6. sms_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sms_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            recipient_phone TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'Sent',
            provider TEXT DEFAULT 'Simulator',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE SET NULL
        );
    """)

    # Migration: Ensure payment columns exist on existing orders table
    cursor.execute("PRAGMA table_info(orders);")
    existing_order_cols = [row["name"] if isinstance(row, sqlite3.Row) else row[1] for row in cursor.fetchall()]
    if "payment_method" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_method TEXT DEFAULT 'Cash';")
    if "payment_status" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'Pending';")
    if "transaction_id" not in existing_order_cols:
        cursor.execute("ALTER TABLE orders ADD COLUMN transaction_id TEXT;")

    # Indexes for performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_number ON orders (order_number);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders (customer_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_customers_phone ON customers (phone);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_foods_category ON foods (category);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items (order_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sms_order ON sms_logs (order_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sms_phone ON sms_logs (recipient_phone);")

    conn.commit()
    conn.close()
    print("Database tables successfully initialized.")


if __name__ == "__main__":
    init_db()
