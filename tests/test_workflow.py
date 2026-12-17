from app.graph.workflow import route_after_analysis


def test_routes_to_responder_when_evidence_is_sufficient():
    assert route_after_analysis({"evidence_sufficient": True, "retry_count": 1}) == "responder"


def test_routes_to_researcher_when_retry_is_available():
    assert route_after_analysis({"evidence_sufficient": False, "retry_count": 1}) == "researcher"


def test_stops_retrying_after_retry_limit():
    # One initial researcher run plus one configured retry = two completed runs.
    assert route_after_analysis({"evidence_sufficient": False, "retry_count": 2}) == "responder"
