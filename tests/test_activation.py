from app.clients import (
    create_client,
    get_client,
    grant_activation_bonus,
)


def test_paid_client_starts_without_bonus():
    client = create_client(
        "activation-basic",
        "activation-basic-key",
        "basic",
    )

    assert client["plan"] == "basic"
    assert client["activation_bonus_granted"] is False


def test_activation_bonus_can_be_granted_once():
    create_client(
        "activation-pro",
        "activation-pro-key",
        "pro",
    )

    first_grant = grant_activation_bonus("activation-pro")
    second_grant = grant_activation_bonus("activation-pro")

    client = get_client("activation-pro")

    assert first_grant is True
    assert second_grant is False
    assert client["activation_bonus_granted"] is True


def test_free_client_cannot_receive_activation_bonus():
    create_client(
        "activation-free",
        "activation-free-key",
        "free",
    )

    result = grant_activation_bonus("activation-free")

    assert result is False


def test_unknown_client_cannot_receive_activation_bonus():
    result = grant_activation_bonus("unknown-activation-client")

    assert result is False

from app.payment import is_payment_successful, is_valid_payment_status


def test_successful_payment_is_recognized():
    assert is_payment_successful("success") is True


def test_non_successful_payment_is_rejected():
    assert is_payment_successful("pending") is False
    assert is_payment_successful("failed") is False
    assert is_payment_successful("cancelled") is False


def test_valid_payment_statuses():
    assert is_valid_payment_status("success") is True
    assert is_valid_payment_status("pending") is True
    assert is_valid_payment_status("failed") is True
    assert is_valid_payment_status("cancelled") is True


def test_unknown_payment_status_is_invalid():
    assert is_valid_payment_status("unknown") is False

from app.payment import activate_paid_plan


def test_successful_payment_activates_basic_plan():
    client = create_client(
        "payment-basic",
        "payment-basic-key",
        "free",
    )

    result = activate_paid_plan(
        "payment-basic",
        "basic",
        "success",
    )

    updated_client = get_client("payment-basic")

    assert result is True
    assert updated_client["plan"] == "basic"
    assert updated_client["activation_bonus_granted"] is True


def test_failed_payment_does_not_activate_plan():
    create_client(
        "payment-failed",
        "payment-failed-key",
        "free",
    )

    result = activate_paid_plan(
        "payment-failed",
        "basic",
        "failed",
    )

    client = get_client("payment-failed")

    assert result is False
    assert client["plan"] == "free"
    assert client["activation_bonus_granted"] is False


def test_pending_payment_does_not_activate_plan():
    create_client(
        "payment-pending",
        "payment-pending-key",
        "free",
    )

    result = activate_paid_plan(
        "payment-pending",
        "pro",
        "pending",
    )

    client = get_client("payment-pending")

    assert result is False
    assert client["plan"] == "free"
    assert client["activation_bonus_granted"] is False


def test_cancelled_payment_does_not_activate_plan():
    create_client(
        "payment-cancelled",
        "payment-cancelled-key",
        "free",
    )

    result = activate_paid_plan(
        "payment-cancelled",
        "business",
        "cancelled",
    )

    client = get_client("payment-cancelled")

    assert result is False
    assert client["plan"] == "free"
    assert client["activation_bonus_granted"] is False