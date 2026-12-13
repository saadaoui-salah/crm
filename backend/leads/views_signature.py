"""Signature identity settings, HTML preview and asset uploads."""

from __future__ import annotations

import io

from django.http import HttpResponse
from PIL import Image, UnidentifiedImageError
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import EmailSignature
from .serializers import EmailSignatureSerializer
from .signature import (
    SIGNATURE_ASSET_DIR,
    render_signature_html,
    signature_asset_url,
    signature_fragmented_bytes,
    signature_profile_bytes,
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {'PNG', 'JPEG', 'GIF', 'WEBP'}
GIF_SIZE = (520, 400)
GIF_BACKGROUND = (19, 24, 34)  # #131822, matches the photo cell
ASSET_BASE_PATH = '/api/email-signature'

UPLOAD_TARGETS = {
    'portrait': {'file': 'portrait-cutout.png', 'returned': 'profile-fragmented.gif'},
    'logo': {'file': 'brand-mark.png', 'returned': 'brand-mark.png'},
}


class SignatureDetailView(APIView):
    def get(self, request):
        return Response(EmailSignatureSerializer(EmailSignature.load()).data)

    def put(self, request):
        instance = EmailSignature.load()
        serializer = EmailSignatureSerializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def patch(self, request):
        instance = EmailSignature.load()
        serializer = EmailSignatureSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class SignaturePreviewView(APIView):
    def get(self, request):
        asset_base = request.build_absolute_uri(ASSET_BASE_PATH)
        portrait_url = signature_asset_url('profile-fragmented.gif', asset_base)
        card = render_signature_html(portrait_url, asset_base)
        html_document = (
            '<!DOCTYPE html>\n'
            '<html lang="en"><head>'
            '<meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="color-scheme" content="light dark">'
            '<title>Email signature preview</title>'
            '</head>'
            '<body style="margin:0; padding:24px; background-color:#f3f4f6;">'
            f'<div style="max-width:680px; margin:0 auto;">{card}</div>'
            '</body></html>'
        )
        return HttpResponse(html_document, content_type='text/html; charset=utf-8')


def _read_image(upload):
    data = upload.read()
    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()
        image = Image.open(io.BytesIO(data))
    except (UnidentifiedImageError, OSError):
        return None
    if (image.format or '').upper() not in ALLOWED_IMAGE_FORMATS:
        return None
    return image


def _save_portrait(image: Image.Image) -> None:
    """Overwrite the portrait source and rebuild a static portrait GIF."""
    portrait = image.convert('RGBA')
    portrait.save(SIGNATURE_ASSET_DIR / 'portrait-cutout.png', format='PNG')

    fitted = portrait.copy()
    fitted.thumbnail((GIF_SIZE[0] - 40, GIF_SIZE[1] - 20))
    canvas = Image.new('RGB', GIF_SIZE, GIF_BACKGROUND)
    x = (GIF_SIZE[0] - fitted.width) // 2
    y = GIF_SIZE[1] - fitted.height
    canvas.paste(fitted, (x, y), fitted)
    frame = canvas.convert('P', palette=Image.Palette.ADAPTIVE, colors=256)
    frame.save(SIGNATURE_ASSET_DIR / 'profile-fragmented.gif', format='GIF')


def _save_logo(image: Image.Image) -> None:
    logo = image.convert('RGBA')
    logo.thumbnail((352, 352))
    logo.save(SIGNATURE_ASSET_DIR / 'brand-mark.png', format='PNG')


class SignatureUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        kind = str(request.query_params.get('kind') or 'portrait').strip().lower()
        target = UPLOAD_TARGETS.get(kind)
        if target is None:
            return Response(
                {'detail': "kind must be 'portrait' or 'logo'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        upload = request.FILES.get('asset')
        if upload is None:
            return Response({'detail': 'asset file is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if upload.size > MAX_UPLOAD_BYTES:
            return Response(
                {'detail': 'Asset is larger than 5 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        image = _read_image(upload)
        if image is None:
            return Response(
                {'detail': 'Unsupported image; use PNG, JPEG, GIF or WEBP.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if kind == 'portrait':
            _save_portrait(image)
            signature_fragmented_bytes.cache_clear()
        else:
            _save_logo(image)
        signature_profile_bytes.cache_clear()

        return Response({'asset_url': f'{ASSET_BASE_PATH}/{target["returned"]}'})
