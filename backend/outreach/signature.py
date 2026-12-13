"""Email signature rendering (dark executive card + animated portrait)."""

from __future__ import annotations

import functools
import html
from pathlib import Path

SIGNATURE_NAME = 'Salah Saadaoui'
SIGNATURE_ROLE = 'Owner / Founder / CEO'
SIGNATURE_COMPANY = 'Leadora'
SIGNATURE_EMAIL = 'salahsaadaoui8@gmail.com'
SIGNATURE_ASSET_DIR = Path(__file__).resolve().parent / 'assets' / 'signature'

# Links are intentionally omitted for now; only the logos are rendered.
SIGNATURE_ICONS = (
    ('icon-globe.gif', 'Website'),
    ('icon-instagram.gif', 'Instagram'),
    ('icon-linkedin.gif', 'LinkedIn'),
    ('icon-facebook.gif', 'Facebook'),
    ('icon-youtube.gif', 'YouTube'),
    ('icon-x.gif', 'X'),
)


@functools.lru_cache(maxsize=1)
def signature_profile_bytes() -> bytes:
    path = SIGNATURE_ASSET_DIR / 'profile.jpg'
    return path.read_bytes() if path.is_file() else b''


@functools.lru_cache(maxsize=1)
def signature_fragmented_bytes() -> bytes:
    path = SIGNATURE_ASSET_DIR / 'profile-fragmented.gif'
    return path.read_bytes() if path.is_file() else b''


SIGNATURE_ASSET_VERSION = '3'


def signature_asset_url(asset_name: str, asset_base_url: str) -> str:
    return f'{asset_base_url.rstrip("/")}/{asset_name}?v={SIGNATURE_ASSET_VERSION}'


def signature_identity() -> dict:
    """Identity shown in the signature; stored settings win over constants."""
    try:
        from .models import EmailSignature

        row = EmailSignature.load()
    except Exception:  # noqa: BLE001 - rendering must not break (migrations, early boot)
        return {
            'name': SIGNATURE_NAME,
            'role': SIGNATURE_ROLE,
            'company': SIGNATURE_COMPANY,
            'email': SIGNATURE_EMAIL,
        }
    return {'name': row.name, 'role': row.role, 'company': row.company, 'email': row.email}


def render_signature_text() -> str:
    identity = signature_identity()
    return (
        f"\n\n--\n{identity['name']}\n{identity['role']}\n"
        f"{identity['company']}\n{identity['email']}\n"
    )


def render_signature_html(tracking_url: str, asset_base_url: str) -> str:
    identity = signature_identity()
    name = html.escape(identity['name'])
    role = html.escape(identity['role'])
    company = html.escape(identity['company'])
    email_address = html.escape(identity['email'])

    def asset(name: str) -> str:
        return html.escape(signature_asset_url(name, asset_base_url), quote=True)

    photo_url = html.escape(tracking_url, quote=True)
    brand_url = asset('brand-mark.png')
    return f'''<style>
.sig-card td {{ box-sizing:border-box; }}
@media only screen and (max-width:680px) {{
  .sig-card, .sig-card tbody, .sig-card tr {{ display:block; width:100%; }}
  .sig-card td {{ display:block; width:100% !important; max-width:100% !important; }}
  .sig-body td {{ padding:16px 20px !important; text-align:center; }}
  .sig-photo td {{ border-left:0 !important; border-top:1px solid #1e2634; padding:16px !important; }}
  .sig-photo img {{ margin:0 auto; }}
  .sig-name {{ font-size:22px !important; }}
}}
</style>
<table width="680" bgcolor="#0d1117" cellpadding="0" cellspacing="0" border="0" role="presentation" class="sig-card" style="width:100%; max-width:680px; border-collapse:collapse; mso-table-lspace:0pt; mso-table-rspace:0pt; background-color:#0d1117; border:1px solid #232a36; border-radius:18px; font-family:Inter,Arial,Helvetica,sans-serif; color:#ffffff;">
  <tbody>
    <tr>
      <td valign="middle" class="sig-body" style="padding:22px 24px; vertical-align:middle; color:#ffffff;">
        <table width="100%" cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse; mso-table-lspace:0pt; mso-table-rspace:0pt;">
          <tbody>
            <tr>
              <td style="padding-bottom:14px;">
                <img src="{brand_url}" alt="Leadora logo" width="28" height="26" border="0" style="display:inline-block; width:28px; height:26px; vertical-align:middle; border:0;" />
                <span style="display:inline-block; margin-left:10px; vertical-align:middle; font-size:20px; font-weight:800; letter-spacing:0.14em; color:#ffffff; text-transform:uppercase;">LEADORA</span>
              </td>
            </tr>
            <tr>
              <td style="padding-bottom:14px;">
                <div style="font-size:26px; font-weight:700; line-height:1.2; color:#ffffff;">{name} <span style="display:inline-block; margin-left:4px; padding:1px 6px; border-radius:999px; background-color:#16A34A; color:#ffffff; font-size:11px; font-weight:700; vertical-align:middle;">Verified</span></div>
                <div style="margin-top:4px; font-size:15px; font-weight:400; line-height:1.4; color:#cbd5e1;">{role}</div>
              </td>
            </tr>
            <tr>
              <td style="font-size:14px; line-height:1.55; color:#e2e8f0;">
                <div style="font-weight:700; color:#ffffff; margin-bottom:2px;">{company}</div>
                <div><a href="mailto:{email_address}" style="color:#e2e8f0; text-decoration:none;">{email_address}</a></div>
              </td>
            </tr>
          </tbody>
        </table>
      </td>
      <td width="290" bgcolor="#131822" valign="middle" align="center" class="sig-photo" style="width:290px; padding:18px 20px 18px 8px; vertical-align:middle; text-align:center; background-color:#131822; border-left:1px solid #1e2634;">
        <img src="{photo_url}" alt="{name} portrait" width="262" height="202" border="0" style="display:block; width:262px; height:202px; border:0; border-radius:12px;" />
      </td>
    </tr>
  </tbody>
</table>'''
