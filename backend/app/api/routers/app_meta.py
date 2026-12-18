"""
App metadata, mobile version check (/min-version), Android App Links (.well-known/assetlinks.json),
and Privacy Policy endpoints.
"""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse

from app.core.config import settings

router = APIRouter(tags=["App Metadata"])


def _version_tuple(version: str) -> tuple[int, ...]:
    parts = []
    for seg in version.strip().lstrip("v").split("."):
        try:
            parts.append(int(seg))
        except ValueError:
            parts.append(0)
    return tuple(parts)


@router.get("/min-version")
@router.get("/api/app/version")
@router.get("/api/v1/app/version")
async def get_app_version(client_version: str = "1.0.0"):
    """Force-update & version check endpoint for Android / PWA clients."""
    needs_update = _version_tuple(client_version) < _version_tuple(settings.MIN_APP_VERSION)
    return {
        "min_version": settings.MIN_APP_VERSION,
        "latest_version": settings.LATEST_APP_VERSION,
        "client_version": client_version,
        "force_update": needs_update,
        "update_url": settings.ANDROID_STORE_URL,
    }


@router.get("/.well-known/assetlinks.json")
async def android_asset_links():
    """Android App Links verification manifest for deep linking."""
    fingerprints = [
        fp.strip()
        for fp in settings.ANDROID_SHA256_FINGERPRINTS.split(",")
        if fp.strip()
    ]
    if not fingerprints:
        return JSONResponse(content=[], status_code=200)

    return [
        {
            "relation": ["delegate_permission/common.handle_all_urls"],
            "target": {
                "namespace": "android_app",
                "package_name": settings.ANDROID_PACKAGE_NAME,
                "sha256_cert_fingerprints": fingerprints,
            },
        }
    ]


@router.get("/privacy-policy", response_class=HTMLResponse)
async def privacy_policy_page():
    """Hosted Privacy Policy URL for Google Play Store compliance."""
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>LevelUP — Privacy Policy</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background:#070B14; color:#E2E8F0; max-width:760px; margin:40px auto; padding:0 20px; line-height:1.65; }
    h1, h2 { color:#22D3EE; }
    a { color:#38BDF8; }
    .card { background:#0B0F19; border:1px solid #1E293B; border-radius:12px; padding:24px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>LevelUP Privacy Policy</h1>
    <p><strong>Effective Date:</strong> 2026</p>
    <h2>1. Information We Collect</h2>
    <p>LevelUP stores only the account and progression information you explicitly provide: email address, hashed password (BCrypt), display name, optional wellness metrics (age, fitness level, sleep/wake schedule), goals, habits, quests, and workout logs.</p>
    <h2>2. How We Use Information</h2>
    <p>Your data powers personalized daily quest scheduling, fatigue readiness modeling, streak protection, and optional AI Coach guidance. Research telemetry uses salted HMAC-SHA256 pseudonymized identifiers.</p>
    <h2>3. Data Sharing & Security</h2>
    <p>All traffic is encrypted over HTTPS. Passwords are never stored in plaintext. We do not sell your personal data to third parties.</p>
    <h2>4. Data Export & Permanent Account Deletion</h2>
    <p>You can export all your data in JSON format or permanently delete your account and all associated records at any time from <strong>Settings &rarr; Delete Account</strong> inside the app.</p>
  </div>
</body>
</html>"""
