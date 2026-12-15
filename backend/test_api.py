import os
from dotenv import load_dotenv
from dhanhq import dhanhq

# Load environment variables
load_dotenv()

client_id = os.getenv("DHAN_CLIENT_ID", "").strip()
access_token = os.getenv("DHAN_ACCESS_TOKEN", "").strip()

print(f"Testing API for Client ID: {client_id}")
print(f"Token Length: {len(access_token)}")
print("-" * 30)

try:
    # Initialize DhanHQ client
    dhan = dhanhq(client_id, access_token)
    
    # Try a simple request to check Funds/Profile
    response = dhan.get_fund_limits()
    print("API RESPONSE:")
    print(response)
except Exception as e:
    print(f"CRITICAL ERROR: {e}")