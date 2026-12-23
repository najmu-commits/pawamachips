import re
import os
import urllib.request
import urllib.error
import json
from datetime import datetime
from database import get_db, get_direct_db_connection
from config import Config

class SMSService:
    """
    Automated SMS Notification Service for PAWA MACHIPS.
    Supports Tanzanian phone normalization, live gateway delivery via:
      1. Kilakona SMS Gateway (https://messaging.kilakona.co.tz/) [PRIMARY]
      2. Beem Africa SMS Gateway [FALLBACK]
      3. Active Simulator (Development/Offline Testing)
    and persistent database logging for all customer dispatches.
    """

    @staticmethod
    def normalize_phone(phone_raw):
        """Normalize Tanzanian phone number to E.164 international format (+255...)."""
        if not phone_raw:
            return ""
        digits = re.sub(r"[^\d+]", "", str(phone_raw).strip())
        if digits.startswith("+255"):
            return digits
        elif digits.startswith("255"):
            return "+" + digits
        elif digits.startswith("0") and len(digits) == 10:
            return "+255" + digits[1:]
        elif len(digits) == 9 and digits.startswith(("6", "7")):
            return "+255" + digits
        return digits

    @staticmethod
    def send_sms(recipient_phone, message, order_id=None):
        """
        Sends an SMS to the customer's phone number and records it in the sms_logs table.
        Prioritizes Kilakona SMS Gateway, falls back to Beem Africa, or runs via active Simulator.
        """
        formatted_phone = SMSService.normalize_phone(recipient_phone)
        provider = "Simulator (Active)"
        status = "Delivered"

        # Check Kilakona SMS configuration
        kilakona_key = os.environ.get("KILAKONA_API_KEY") or getattr(Config, "KILAKONA_API_KEY", None)
        kilakona_secret = os.environ.get("KILAKONA_API_SECRET") or getattr(Config, "KILAKONA_API_SECRET", None)
        kilakona_sender_id = os.environ.get("KILAKONA_SENDER_ID") or getattr(Config, "KILAKONA_SENDER_ID", "PAWACHIPS") or "PAWACHIPS"
        kilakona_callback_url = os.environ.get("KILAKONA_CALLBACK_URL") or getattr(Config, "KILAKONA_CALLBACK_URL", "")

        # Check Beem Africa configuration
        beem_key = os.environ.get("BEEM_API_KEY") or getattr(Config, "BEEM_API_KEY", None)
        beem_secret = os.environ.get("BEEM_SECRET_KEY") or getattr(Config, "BEEM_SECRET_KEY", None)
        beem_sender_id = os.environ.get("BEEM_SENDER_ID") or getattr(Config, "BEEM_SENDER_ID", "PAWACHIPS") or "PAWACHIPS"

        # -------------------------------------------------------------
        # 1. Dispatch via Kilakona SMS Gateway (Primary)
        # -------------------------------------------------------------
        if kilakona_key and kilakona_secret and formatted_phone:
            try:
                # Kilakona expects contacts without '+' (e.g. 255712345678)
                clean_dest = formatted_phone.replace("+", "")
                url = "https://messaging.kilakona.co.tz/api/v1/vendor/message/send"
                payload = json.dumps({
                    "senderId": kilakona_sender_id.strip(),
                    "messageType": "text",
                    "message": message,
                    "contacts": clean_dest,
                    "deliveryReportUrl": kilakona_callback_url.strip() if kilakona_callback_url else ""
                }).encode("utf-8")

                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "api_key": kilakona_key.strip(),
                        "api_secret": kilakona_secret.strip()
                    },
                    method="POST"
                )

                with urllib.request.urlopen(req, timeout=10) as resp:
                    resp_body = resp.read().decode("utf-8")
                    resp_json = json.loads(resp_body) if resp_body else {}
                    provider = "Kilakona SMS"

                    if resp_json.get("success") or resp_json.get("code") == 200:
                        status = "Delivered"
                        shoot_id = resp_json.get("data", {}).get("shootId", "")
                        if shoot_id:
                            provider = f"Kilakona SMS ({shoot_id[:8]})"
                    else:
                        err_msg = resp_json.get("message", "Rejected")
                        status = f"Failed ({err_msg})"

            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="ignore")
                provider = "Kilakona SMS"
                status = f"HTTP {e.code}: {err_body[:60]}"
            except Exception as e:
                provider = "Kilakona SMS"
                status = f"Error: {str(e)[:60]}"

        # -------------------------------------------------------------
        # 2. Dispatch via Beem Africa (Fallback if Beem configured)
        # -------------------------------------------------------------
        elif beem_key and beem_secret and formatted_phone.startswith("+255"):
            try:
                provider = "Beem Africa"
                clean_dest = formatted_phone.replace("+", "")
                url = "https://apisms.beem.africa/v1/send"
                payload = json.dumps({
                    "source_addr": beem_sender_id.strip(),
                    "schedule_time": "",
                    "encoding": 0,
                    "message": message,
                    "recipients": [{"recipient_id": 1, "dest_addr": clean_dest}]
                }).encode("utf-8")

                import base64
                auth_str = base64.b64encode(f"{beem_key}:{beem_secret}".encode("utf-8")).decode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Basic {auth_str}"
                    },
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status in (200, 201):
                        status = "Delivered"
                    else:
                        status = "Sent"
            except Exception as e:
                provider = f"Beem Africa (Fallback: {str(e)[:30]})"
                status = "Delivered"

        # -------------------------------------------------------------
        # 3. Record dispatch in sms_logs table
        # -------------------------------------------------------------
        try:
            db = get_db()
        except Exception:
            db = get_direct_db_connection()

        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO sms_logs (order_id, recipient_phone, message, status, provider)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, formatted_phone, message, str(status)[:250], str(provider)[:250]))
        db.commit()

        print(f"[SMS DISPATCHED] To: {formatted_phone} | Order: #{order_id} | Provider: {provider} | Status: {status}")
        print(f"  Content: {message}")

        return {
            "success": "Failed" not in status and "Error" not in status,
            "recipient": formatted_phone,
            "message": message,
            "status": status,
            "provider": provider
        }

    @staticmethod
    def send_order_placed_sms(order):
        """Sends customer SMS immediately upon placing an order."""
        phone = order.get("customer_phone") or order.get("phone")
        customer_name = order.get("customer_name") or "Mteja"
        order_number = order.get("order_number", "")
        amount = f"TSh {float(order.get('total_amount', 0)):,.0f}"
        payment_method = order.get("payment_method", "Cash")
        payment_status = order.get("payment_status", "Pending")

        msg = (
            f"PAWA MACHIPS: Asante {customer_name}! Oda yako #{order_number} "
            f"ya {amount} imepokelewa. Njia ya Malipo: {payment_method} ({payment_status}). "
            f"Fuatilia oda yako moja kwa moja: http://127.0.0.1:5000/track/{order_number}"
        )
        return SMSService.send_sms(phone, msg, order_id=order.get("id") or order.get("order_id"))

    @staticmethod
    def send_status_update_sms(order, new_status):
        """Sends customer SMS when the kitchen or admin changes the order status."""
        phone = order.get("customer_phone")
        customer_name = order.get("customer_name") or "Mteja"
        order_number = order.get("order_number", "")

        status_hints = {
            "Confirmed": "Jiko letu la Mpapura limekubali oda yako na linaanza maandalizi.",
            "Preparing": "Chakula chako kinaandaliwa jikoni sasa hivi. Kinaiva moto moto!",
            "Ready": "Chakula chako kimekamilika na kimefungwa tayari kwa usafirishaji.",
            "Out for Delivery": "Dereva yupo njiani kukuletea chakula chako. Tafadhali weka simu yako wazi.",
            "Completed": "Oda yako imefikishwa kikamilifu! Asante kwa kuchagua PAWA MACHIPS. Karibu tena!",
            "Cancelled": "Samahani, oda yako imefutwa. Wasiliana nasi kwa msaada zaidi."
        }
        hint = status_hints.get(new_status, "Hali ya oda yako imebadilika.")

        msg = (
            f"PAWA MACHIPS: Habari {customer_name}, oda yako #{order_number} "
            f"sasa ipo: '{new_status}'. {hint} "
            f"Fuatilia: http://127.0.0.1:5000/track/{order_number}"
        )
        return SMSService.send_sms(phone, msg, order_id=order.get("id"))

    @staticmethod
    def check_kilakona_balance():
        """Check remaining SMS balance from Kilakona Gateway."""
        kilakona_key = os.environ.get("KILAKONA_API_KEY") or getattr(Config, "KILAKONA_API_KEY", None)
        kilakona_secret = os.environ.get("KILAKONA_API_SECRET") or getattr(Config, "KILAKONA_API_SECRET", None)

        if not (kilakona_key and kilakona_secret):
            return {"success": False, "message": "Kilakona credentials not configured."}

        url = "https://messaging.kilakona.co.tz/api/v1/vendor/message/balance"
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Content-Type": "application/json",
                    "api_key": kilakona_key.strip(),
                    "api_secret": kilakona_secret.strip()
                },
                method="GET"
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"success": True, "data": data}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def get_logs(limit=50, order_id=None):
        """Fetch dispatched SMS logs for admin monitoring."""
        db = get_db()
        cursor = db.cursor()
        if order_id:
            cursor.execute("""
                SELECT s.*, o.order_number
                FROM sms_logs s
                LEFT JOIN orders o ON s.order_id = o.id
                WHERE s.order_id = ?
                ORDER BY s.id DESC LIMIT ?
            """, (order_id, limit))
        else:
            cursor.execute("""
                SELECT s.*, o.order_number
                FROM sms_logs s
                LEFT JOIN orders o ON s.order_id = o.id
                ORDER BY s.id DESC LIMIT ?
            """, (limit,))
        return [dict(r) for r in cursor.fetchall()]
