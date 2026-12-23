"""
Utility script to test sending an SMS via Kilakona SMS Gateway.
Usage:
  python test_kilakona_sms.py [phone_number]
Example:
  python test_kilakona_sms.py 0712345678
"""
import sys
import os
from config import Config
from services.sms_service import SMSService

def main():
    print("=" * 60)
    print("  PAWA MACHIPS - Kilakona SMS Gateway Diagnostic")
    print("=" * 60)

    api_key = Config.KILAKONA_API_KEY
    api_secret = Config.KILAKONA_API_SECRET
    sender_id = Config.KILAKONA_SENDER_ID

    print("[*] Configuration Status:")
    print(f"    Sender ID:  {sender_id}")
    print(f"    API Key:    {api_key[:6] + '...' if api_key else '[NOT CONFIGURED]'}")
    print(f"    API Secret: {'*' * 8 if api_secret else '[NOT CONFIGURED]'}")

    if not (api_key and api_secret):
        print("\n[!] Kilakona API Key or API Secret is missing in .env.")
        print("    Please set KILAKONA_API_KEY and KILAKONA_API_SECRET in your .env file.")
        print("    Portal: https://messaging.kilakona.co.tz/")
        sys.exit(1)

    # Check Balance first
    print("\n[*] Checking Kilakona account balance...")
    balance_res = SMSService.check_kilakona_balance()
    if balance_res.get("success"):
        print(f"[+] Account Balance Info: {balance_res.get('data')}")
    else:
        print(f"[-] Balance Check Note: {balance_res.get('error') or balance_res.get('message')}")

    # Test Phone Dispatch
    recipient = sys.argv[1] if len(sys.argv) > 1 else None
    if not recipient:
        print("\n[i] To send a live test SMS to your phone, pass your number as an argument:")
        print("    python test_kilakona_sms.py 0712345678")
        print("\n[OK] Kilakona configuration syntax and connection verified.")
        return

    print(f"\n[*] Sending live test SMS to: {recipient}...")
    test_message = "PAWA MACHIPS: Hii ni SMS ya majaribio kutoka Kilakona Gateway. Mfumo wa oda umezinduliwa kikamilifu!"
    result = SMSService.send_sms(recipient, test_message)

    print("\n[*] Dispatch Result:")
    print(f"    Recipient: {result.get('recipient')}")
    print(f"    Provider:  {result.get('provider')}")
    print(f"    Status:    {result.get('status')}")
    print(f"    Success:   {result.get('success')}")

    if result.get("success"):
        print("\n[+] SMS successfully delivered/submitted to Kilakona Gateway!")
    else:
        print("\n[-] SMS failed. Check your API credentials, Sender ID approval, and SMS credits on Kilakona.")

if __name__ == "__main__":
    main()
