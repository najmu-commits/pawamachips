"""
Helper script to test connection to Aiven MySQL, initialize tables, and verify seeding.
Run via: python test_aiven_connection.py
"""
import sys
import os
from config import Config
from database import connect_mysql, init_db
from seed_data import seed_database

def main():
    print("=" * 60)
    print("  PAWA MACHIPS - Aiven MySQL Connection Diagnostic")
    print("=" * 60)

    if not Config.USE_MYSQL:
        print("[!] Warning: Neither MYSQL_URI nor MYSQL_HOST is defined in .env or environment.")
        print("    Please copy .env.example to .env and insert your Aiven MySQL credentials.")
        sys.exit(1)

    print("[*] Configuration detected:")
    if Config.MYSQL_URI:
        # Mask password in printed URI for security
        import re
        masked_uri = re.sub(r":([^@]+)@", ":****@", Config.MYSQL_URI)
        print(f"    MYSQL_URI: {masked_uri}")
    else:
        print(f"    Host:     {Config.MYSQL_HOST}:{Config.MYSQL_PORT}")
        print(f"    User:     {Config.MYSQL_USER}")
        print(f"    Database: {Config.MYSQL_DB}")

    print("\n[*] Attempting SSL connection to Aiven MySQL...")
    try:
        conn = connect_mysql()
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION() as version, DATABASE() as db, USER() as user")
        row = cursor.fetchone()
        print("[+] SUCCESS: Connected to Aiven MySQL successfully!")
        print(f"    MySQL Version: {row.get('version')}")
        print(f"    Active DB:     {row.get('db')}")
        print(f"    Authenticated: {row.get('user')}")
        conn.close()
    except Exception as e:
        print(f"[-] FAILED: Could not connect to Aiven MySQL: {e}")
        print("\nTroubleshooting tips:")
        print("  1. Verify the Service URI or Host/Port/Password in .env")
        print("  2. Ensure your Aiven service state is 'RUNNING'")
        print("  3. Check that your IP address is not blocked by Aiven IP filters (or allow all IPs)")
        sys.exit(1)

    print("\n[*] Initializing database tables on Aiven MySQL...")
    try:
        init_db()
        print("[+] SUCCESS: Tables initialized successfully.")
    except Exception as e:
        print(f"[-] FAILED: Table initialization error: {e}")
        sys.exit(1)

    print("\n[*] Seeding initial admin and menu items...")
    try:
        seed_database()
        print("[+] SUCCESS: Seed data applied successfully.")
    except Exception as e:
        print(f"[-] FAILED: Seeding error: {e}")
        sys.exit(1)

    print("\n[OK] Aiven MySQL is completely configured and ready for PAWA MACHIPS!")

if __name__ == "__main__":
    main()
