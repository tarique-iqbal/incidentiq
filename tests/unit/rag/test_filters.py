from incidentiq.rag.retrieval.filters import RetrievalFilters


def test_to_dict_omits_none_fields() -> None:
    filters = RetrievalFilters(service="kafka")
    assert filters.to_dict() == {"service": "kafka"}


def test_to_dict_empty_when_all_none() -> None:
    assert RetrievalFilters().to_dict() == {}


def test_to_dict_includes_all_set_fields() -> None:
    filters = RetrievalFilters(type="runbook", service="kafka", topic="consumer-lag")
    assert filters.to_dict() == {
        "type": "runbook",
        "service": "kafka",
        "topic": "consumer-lag",
    }
