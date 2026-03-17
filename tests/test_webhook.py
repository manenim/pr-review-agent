from __future__ import annotations

import hashlib
import hmac
import json

import pytest


def compute_signature(payload: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


class TestWebhookSignature:
    def test_valid_signature(self):
        from app.api.webhook import verify_signature

        secret = "test-secret"
        payload = b'{"action": "opened"}'
        sig = compute_signature(payload, secret)

        assert verify_signature(payload, sig, secret) is True

    def test_invalid_signature(self):
        from app.api.webhook import verify_signature

        secret = "test-secret"
        payload = b'{"action": "opened"}'
        wrong_sig = "sha256=0000000000000000000000000000000000000000000000000000000000000000"

        assert verify_signature(payload, wrong_sig, secret) is False

    def test_missing_prefix(self):
        from app.api.webhook import verify_signature

        secret = "test-secret"
        payload = b'{"action": "opened"}'

        assert verify_signature(payload, "invalid", secret) is False

    def test_tampered_payload(self):
        from app.api.webhook import verify_signature

        secret = "test-secret"
        original = b'{"action": "opened"}'
        sig = compute_signature(original, secret)
        tampered = b'{"action": "closed"}'

        assert verify_signature(tampered, sig, secret) is False
