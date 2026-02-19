import pytest

from incidentiq.domain.exceptions import InvalidRecommendationError
from incidentiq.domain.recommendation import Recommendation


def test_creates_valid_recommendation() -> None:
    recommendation = Recommendation(action="Restart pod", rationale="OOMKilled")
    assert recommendation.requires_approval is True


def test_rejects_empty_action() -> None:
    with pytest.raises(InvalidRecommendationError):
        Recommendation(action="  ", rationale="OOMKilled")


def test_rejects_empty_rationale() -> None:
    with pytest.raises(InvalidRecommendationError):
        Recommendation(action="Restart pod", rationale=" ")
