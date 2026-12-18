import uuid
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.config import Settings
from app.core.database import Base, engine


def test_asyncpg_sslmode_translation():
    s = Settings(DATABASE_URL="postgresql://user:pass@ep-cool.neon.tech/neondb?sslmode=require&channel_binding=require")
    assert s.DATABASE_URL == "postgresql+asyncpg://user:pass@ep-cool.neon.tech/neondb?ssl=require"


@pytest.mark.asyncio
async def test_production_auth_versioning_headers_and_deletion():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Health check includes DB connectivity and security headers
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "online"
        assert health.json()["database"] == "connected"
        assert health.headers.get("X-Content-Type-Options") == "nosniff"
        assert health.headers.get("X-Frame-Options") == "DENY"
        assert "X-Request-ID" in health.headers

        # 2. App version & metadata endpoints
        ver = await client.get("/api/v1/app/version?client_version=0.1.0")
        assert ver.status_code == 200
        assert ver.json()["force_update"] is True

        ver_ok = await client.get("/min-version?client_version=1.0.0")
        assert ver_ok.status_code == 200
        assert ver_ok.json()["force_update"] is False

        assetlinks = await client.get("/.well-known/assetlinks.json")
        assert assetlinks.status_code == 200

        privacy = await client.get("/privacy-policy")
        assert privacy.status_code == 200
        assert "LevelUP Privacy Policy" in privacy.text

        # 3. Register on /api/v1 & receive refresh_token
        email = f"alex.hunter.{uuid.uuid4().hex[:8]}@example.com"
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "Password123!", "name": "Alex Hunter"},
        )
        assert reg.status_code == 200
        reg_data = reg.json()
        access_token = reg_data["access_token"]
        refresh_token = reg_data["refresh_token"]
        assert refresh_token is not None

        # 4. Rotate refresh token
        ref = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert ref.status_code == 200
        new_access = ref.json()["access_token"]
        new_refresh = ref.json()["refresh_token"]
        assert new_refresh != refresh_token

        # Old rotated token must be rejected
        reused = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert reused.status_code == 401

        headers = {"Authorization": f"Bearer {new_access}"}

        # 5. Register FCM device token & paginated notifications
        dev = await client.post(
            "/api/v1/notifications/device-token",
            json={"token": "fcm_sample_token_1234567890", "platform": "android"},
            headers=headers,
        )
        assert dev.status_code == 200

        notifs = await client.get("/api/v1/notifications?limit=5&offset=0", headers=headers)
        assert notifs.status_code == 200

        # 6. Wrong password cannot delete account
        bad_del = await client.request(
            "DELETE",
            "/api/v1/auth/account",
            json={"password": "WrongPassword!"},
            headers=headers,
        )
        assert bad_del.status_code == 403

        # 7. Correct password permanently deletes account & data
        good_del = await client.request(
            "DELETE",
            "/api/v1/auth/account",
            json={"password": "Password123!"},
            headers=headers,
        )
        assert good_del.status_code == 200

        # Deleted user cannot fetch /me
        me_after = await client.get("/api/v1/auth/me", headers=headers)
        assert me_after.status_code == 401
