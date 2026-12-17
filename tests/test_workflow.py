from app.graph.workflow import route_after_analysis


def test_routes_to_responder_when_evidence_is_sufficient():
    assert route_after_analysis({"evidence_sufficient": True, "retry_count": 0}) == "responder"


def test_routes_to_researcher_when_retry_is_available():
    assert route_after_analysis({"evidence_sufficient": False, "retry_count": 0}) == "researcher"
