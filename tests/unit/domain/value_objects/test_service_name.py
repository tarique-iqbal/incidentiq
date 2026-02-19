import pytest

from incidentiq.domain.exceptions import InvalidServiceNameError
from incidentiq.domain.value_objects.service_name import ServiceName


@pytest.mark.parametrize(
    "name", ["order-service", "payment-service", "identity-service", "a"]
)
def test_accepts_valid_kebab_case_names(name: str) -> None:
    assert ServiceName(name).value == name


@pytest.mark.parametrize(
    "name",
    [
        "",
        "Order-Service",
        "order_service",
        "-order-service",
        "order-service-",
        "order--service",
    ],
)
def test_rejects_invalid_names(name: str) -> None:
    with pytest.raises(InvalidServiceNameError):
        ServiceName(name)


def test_str_returns_value() -> None:
    assert str(ServiceName("order-service")) == "order-service"
