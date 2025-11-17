"""Debug script to test middleware and dependency injection."""
import requests
from jose import jwt
from datetime import datetime, timedelta

# Generate token
JWT_SECRET = "dev-secret-change-in-production"
payload = {
    "sub": "test-user",
    "tenant_id": "test-tenant",
    "type": "access",
    "exp": datetime.utcnow() + timedelta(hours=1),
    "iat": datetime.utcnow(),
    "email": "test@example.com",
    "scopes": []
}
token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")

headers = {"Authorization": f"Bearer {token}"}

print("Testing middleware...")
print(f"Token: {token[:50]}...")

# Test health endpoint (no auth required)
print("\n1. Health endpoint (no auth):")
r = requests.get("http://localhost:8003/health")
print(f"   Status: {r.status_code}, Response: {r.json()}")

# Test root endpoint
print("\n2. Root endpoint (no auth):")
r = requests.get("http://localhost:8003/")
print(f"   Status: {r.status_code}, Response: {r.json()}")

# Test customers endpoint with auth
print("\n3. Customers endpoint (with auth):")
r = requests.post(
    "http://localhost:8003/customers",
    json={"name": "Test", "email": "test@example.com"},
    headers=headers
)
print(f"   Status: {r.status_code}")
print(f"   Response: {r.text[:500]}")
