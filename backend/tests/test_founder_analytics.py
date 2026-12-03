from types import SimpleNamespace
from unittest.mock import MagicMock


def test_founder_analytics_count_by_serializes_pipeline_stage_and_normalizes_status():
    """Regression test: PipelineStage model objects must serialize to their .name string, never object repr."""
    from app.api.v1.dashboard import get_founder_analytics

    # Verify the count_by logic by calling get_founder_analytics with mocked DB & Founder user
    stage_new = SimpleNamespace(name="New Lead")
    stage_qual = SimpleNamespace(name="Qualified")
    lead_1 = SimpleNamespace(stage=stage_new, branch_id="b1", created_at=None)
    lead_2 = SimpleNamespace(stage=stage_qual, branch_id="b1", created_at=None)
    lead_3 = SimpleNamespace(stage=None, branch_id="b1", created_at=None)

    proj_1 = SimpleNamespace(status="Active", branch_id="b1", created_at=None)
    proj_2 = SimpleNamespace(status="ACTIVE", branch_id="b1", created_at=None)

    db = MagicMock()
    # Map query(Model) to return appropriate lists
    def query_side_effect(model):
        q = MagicMock()
        q.filter.return_value = q
        q.order_by.return_value = q
        q.limit.return_value = q
        name = getattr(model, "__name__", "")
        if name == "Lead":
            q.all.return_value = [lead_1, lead_2, lead_3]
        elif name == "Project":
            q.all.return_value = [proj_1, proj_2]
        elif name in ("Branch", "Department", "Invoice", "Payment", "Employee", "SupportTicket", "AuditLog"):
            q.all.return_value = []
        else:
            q.all.return_value = []
        return q

    db.query.side_effect = query_side_effect
    founder_user = SimpleNamespace(id="u1", email="deepak@humeen.com", roles=[SimpleNamespace(name="Founder")])

    import app.middleware.auth_middleware as auth_mw
    orig_req = auth_mw.require_founder_only
    auth_mw.require_founder_only = lambda **kwargs: None
    try:
        res = get_founder_analytics(period="monthly", current_user=founder_user, db=db)
    finally:
        auth_mw.require_founder_only = orig_req

    leads_by_stage = res["pie_charts"]["leads_by_stage"]
    stage_names = {item["name"] for item in leads_by_stage}
    assert stage_names == {"New Lead", "Qualified", "Unassigned"}
    for name in stage_names:
        assert "<" not in name and "object at" not in name

    projects_by_status = res["pie_charts"]["projects_by_status"]
    assert projects_by_status == [{"name": "Active", "value": 2}]
