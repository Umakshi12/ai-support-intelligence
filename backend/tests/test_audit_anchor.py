import hashlib
import hmac

import pytest

from scripts.audit_anchor import canonical_json, sign_manifest, verify_manifest


def test_signed_manifest_round_trip_and_stable_canonicalization():
    key = b"test-audit-anchor-signing-key-32-bytes"
    payload = {"format_version": 1, "anchors": [{"draft_id": "draft-1", "event_count": 3}]}
    signed = sign_manifest(payload, key)
    assert verify_manifest(signed, key) == payload
    assert canonical_json({"b": 2, "a": 1}) == canonical_json({"a": 1, "b": 2})


def test_manifest_tampering_is_detected():
    key = b"test-audit-anchor-signing-key-32-bytes"
    signed = sign_manifest({"format_version": 1, "anchors": []}, key)
    signed["anchors"].append({"draft_id": "tampered"})
    with pytest.raises(ValueError, match="signature"):
        verify_manifest(signed, key)


def test_manifest_signed_with_wrong_key_is_rejected():
    signed = sign_manifest({"format_version": 1, "anchors": []}, b"first-key")
    with pytest.raises(ValueError, match="signature"):
        verify_manifest(signed, b"second-key")
