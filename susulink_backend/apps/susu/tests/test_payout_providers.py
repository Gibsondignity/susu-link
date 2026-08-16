import pytest

from apps.susu.providers import MockPayoutProvider


@pytest.mark.django_db
class TestMockPayoutProvider:
    def test_initiate_payout_returns_reference(self):
        provider = MockPayoutProvider()

        class FakeIntent:
            id = "test-intent-id"
            amount = "100.00"
            currency = "GHS"

        result = provider.initiate_payout(FakeIntent())
        assert "provider_reference" in result
        assert "MOCK-PAYOUT" in result["provider_reference"]

    def test_get_status_returns_processing(self):
        provider = MockPayoutProvider()
        result = provider.get_status("MOCK-REF-123")
        assert result["status"] == "PROCESSING"

    def test_cancel_payout_returns_cancelled(self):
        provider = MockPayoutProvider()
        result = provider.cancel_payout("MOCK-REF-123")
        assert result["status"] == "CANCELLED"

    def test_simulate_success_returns_succeeded(self):
        provider = MockPayoutProvider()

        class FakeIntent:
            id = "test-intent-id"
            amount = "100.00"
            currency = "GHS"

        result = provider.simulate_success(FakeIntent())
        assert result["status"] == "SUCCEEDED"
        assert result["amount"] == "100.00"

    def test_simulate_failure_returns_failed(self):
        provider = MockPayoutProvider()

        class FakeIntent:
            id = "test-intent-id"
            amount = "100.00"
            currency = "GHS"

        result = provider.simulate_failure(FakeIntent(), failure_code="TEST_ERROR", failure_reason="Test failure")
        assert result["status"] == "FAILED"
        assert result["failure_code"] == "TEST_ERROR"

