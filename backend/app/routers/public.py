"""Public pages — Privacy Policy & Terms for Facebook App compliance."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


PRIVACY_POLICY_HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Privacy Policy - BotFB</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f1117; color: #c9cdd4; line-height: 1.8; padding: 2rem; }
        .container { max-width: 720px; margin: 0 auto; }
        h1 { color: #fff; font-size: 2rem; margin-bottom: 0.5rem; }
        h2 { color: #e0e0e0; font-size: 1.25rem; margin: 2rem 0 0.5rem; border-bottom: 1px solid #1e2130; padding-bottom: 0.5rem; }
        p, li { margin-bottom: 0.75rem; }
        ul { padding-left: 1.5rem; }
        .updated { color: #6b7280; font-size: 0.875rem; margin-bottom: 2rem; }
        a { color: #818cf8; }
        .footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #1e2130; color: #6b7280; font-size: 0.875rem; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Privacy Policy</h1>
        <p class="updated">Last updated: February 25, 2026</p>

        <h2>1. Information We Collect</h2>
        <p>When you use BotFB, we collect the following information:</p>
        <ul>
            <li><strong>Facebook Account Data:</strong> Your name, email, and profile information provided by Facebook when you connect your account.</li>
            <li><strong>Facebook Page Data:</strong> Page name, page ID, and page access tokens to manage and publish content on your behalf.</li>
            <li><strong>Content Data:</strong> Posts, messages, and media that you create or schedule through our platform.</li>
            <li><strong>Usage Data:</strong> Log data, timestamps, and interaction patterns for improving our service.</li>
        </ul>

        <h2>2. How We Use Your Information</h2>
        <ul>
            <li>To publish and schedule content to your Facebook Pages as instructed by you.</li>
            <li>To generate AI-powered content suggestions based on your content rules.</li>
            <li>To display analytics and insights about your published posts.</li>
            <li>To maintain and improve our service.</li>
        </ul>

        <h2>3. Data Storage & Security</h2>
        <ul>
            <li>All Facebook access tokens are <strong>encrypted at rest</strong> using industry-standard encryption.</li>
            <li>We use secure HTTPS connections for all data transmission.</li>
            <li>Access to your data is restricted to authenticated users only.</li>
            <li>We do not sell, rent, or share your personal data with third parties.</li>
        </ul>

        <h2>4. Facebook Data</h2>
        <p>We access Facebook data solely to provide the services you have requested. We comply with <a href="https://developers.facebook.com/policy/" target="_blank">Facebook Platform Policy</a>. You can revoke access at any time through your Facebook Settings.</p>

        <h2>5. Data Retention</h2>
        <p>We retain your data for as long as your account is active. You may request deletion of your data at any time by contacting us.</p>

        <h2>6. Your Rights</h2>
        <ul>
            <li>Access your personal data stored in our system.</li>
            <li>Request correction or deletion of your data.</li>
            <li>Revoke Facebook permissions at any time.</li>
            <li>Export your data in a machine-readable format.</li>
        </ul>

        <h2>7. Contact</h2>
        <p>For questions about this Privacy Policy, contact us at the email address associated with your account.</p>

        <div class="footer">
            <p>&copy; 2026 BotFB. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""

TERMS_HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Terms of Service - BotFB</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f1117; color: #c9cdd4; line-height: 1.8; padding: 2rem; }
        .container { max-width: 720px; margin: 0 auto; }
        h1 { color: #fff; font-size: 2rem; margin-bottom: 0.5rem; }
        h2 { color: #e0e0e0; font-size: 1.25rem; margin: 2rem 0 0.5rem; border-bottom: 1px solid #1e2130; padding-bottom: 0.5rem; }
        p, li { margin-bottom: 0.75rem; }
        ul { padding-left: 1.5rem; }
        .updated { color: #6b7280; font-size: 0.875rem; margin-bottom: 2rem; }
        a { color: #818cf8; }
        .footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #1e2130; color: #6b7280; font-size: 0.875rem; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Terms of Service</h1>
        <p class="updated">Last updated: February 25, 2026</p>

        <h2>1. Acceptance</h2>
        <p>By using BotFB, you agree to these Terms of Service and our Privacy Policy.</p>

        <h2>2. Service Description</h2>
        <p>BotFB provides automated content creation, scheduling, and publishing tools for Facebook Pages. We use AI to generate content suggestions and automate posting schedules.</p>

        <h2>3. User Responsibilities</h2>
        <ul>
            <li>You are responsible for all content published through your account.</li>
            <li>You must comply with Facebook's Community Standards and Terms of Service.</li>
            <li>You must not use the service for spam, misleading content, or any unlawful purpose.</li>
        </ul>

        <h2>4. Limitation of Liability</h2>
        <p>BotFB is provided "as is" without warranties. We are not liable for any damages resulting from the use of our service, including but not limited to content removal by Facebook or account restrictions.</p>

        <h2>5. Termination</h2>
        <p>We reserve the right to suspend or terminate accounts that violate these terms.</p>

        <div class="footer">
            <p>&copy; 2026 BotFB. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""

DATA_DELETION_HTML = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Deletion - BotFB</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f1117; color: #c9cdd4; line-height: 1.8; padding: 2rem; }
        .container { max-width: 720px; margin: 0 auto; }
        h1 { color: #fff; font-size: 2rem; margin-bottom: 0.5rem; }
        h2 { color: #e0e0e0; font-size: 1.25rem; margin: 2rem 0 0.5rem; border-bottom: 1px solid #1e2130; padding-bottom: 0.5rem; }
        p, li { margin-bottom: 0.75rem; }
        ul, ol { padding-left: 1.5rem; }
        .updated { color: #6b7280; font-size: 0.875rem; margin-bottom: 2rem; }
        .footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #1e2130; color: #6b7280; font-size: 0.875rem; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Data Deletion Instructions</h1>
        <p class="updated">Last updated: February 25, 2026</p>

        <h2>How to Delete Your Data</h2>
        <p>You can request deletion of all your data associated with BotFB by following these steps:</p>
        <ol>
            <li>Go to your <strong>Facebook Settings → Apps and Websites</strong>.</li>
            <li>Find <strong>BotFB</strong> and click <strong>Remove</strong>.</li>
            <li>This will revoke all access and we will delete your data within 30 days.</li>
        </ol>

        <h2>What Gets Deleted</h2>
        <ul>
            <li>Your account and profile information</li>
            <li>All stored Facebook access tokens</li>
            <li>Draft posts and scheduled content</li>
            <li>Publishing history and analytics data</li>
        </ul>

        <div class="footer">
            <p>&copy; 2026 BotFB. All rights reserved.</p>
        </div>
    </div>
</body>
</html>
"""


@router.get("/privacy", response_class=HTMLResponse)
async def privacy_policy():
    return PRIVACY_POLICY_HTML


@router.get("/terms", response_class=HTMLResponse)
async def terms_of_service():
    return TERMS_HTML


@router.get("/data-deletion", response_class=HTMLResponse)
async def data_deletion():
    return DATA_DELETION_HTML
