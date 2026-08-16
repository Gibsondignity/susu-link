import abc
import logging
import uuid

logger = logging.getLogger(__name__)


class PayoutProvider(abc.ABC):
    @abc.abstractmethod
    def initiate_payout(self, payout_intent):
        raise NotImplementedError

    @abc.abstractmethod
    def get_status(self, provider_reference):
        raise NotImplementedError

    @abc.abstractmethod
    def cancel_payout(self, provider_reference):
        raise NotImplementedError


class MockPayoutProvider(PayoutProvider):
    def _format_reference(self, payout_intent):
        intent_id = getattr(payout_intent, "id", None)
        if intent_id is None:
            return f"MOCK-PAYOUT-{uuid.uuid4().hex[:12].upper()}"
        if hasattr(intent_id, "hex"):
            return f"MOCK-PAYOUT-{intent_id.hex[:12].upper()}"
        return f"MOCK-PAYOUT-{str(intent_id)[:12].upper()}"

    def initiate_payout(self, payout_intent):
        logger.info(
            "MockPayoutProvider: initiating payout for intent %s amount %s %s",
            payout_intent.id,
            payout_intent.amount,
            payout_intent.currency,
        )
        return {
            "provider_reference": self._format_reference(payout_intent),
            "status": "PROCESSING",
            "message": "Mock payout initiated. No real money moved.",
        }

    def get_status(self, provider_reference):
        return {
            "provider_reference": provider_reference,
            "status": "PROCESSING",
            "message": "Mock provider status check.",
        }

    def cancel_payout(self, provider_reference):
        return {
            "provider_reference": provider_reference,
            "status": "CANCELLED",
            "message": "Mock payout cancelled.",
        }

    def simulate_success(self, payout_intent):
        logger.info("MockPayoutProvider: simulating success for intent %s", payout_intent.id)
        return {
            "provider_reference": self._format_reference(payout_intent),
            "status": "SUCCEEDED",
            "amount": str(payout_intent.amount),
            "currency": payout_intent.currency,
            "message": "Mock payout succeeded.",
        }

    def simulate_failure(self, payout_intent, failure_code="PROVIDER_ERROR", failure_reason="Mock provider failure."):
        logger.warning(
            "MockPayoutProvider: simulating failure for intent %s code=%s reason=%s",
            payout_intent.id,
            failure_code,
            failure_reason,
        )
        return {
            "provider_reference": self._format_reference(payout_intent),
            "status": "FAILED",
            "failure_code": failure_code,
            "failure_reason": failure_reason,
            "message": "Mock payout failed.",
        }
