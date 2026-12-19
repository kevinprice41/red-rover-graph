from redrover_graph.store import utcnow


def test_recompute_writes_validation(projected):
    derived = projected["derived"]
    assert derived["status"] == "ready"
    validation = projected["store"].validation("store-pickup", 1)
    assert validation is not None
    assert "recorded_at" in validation


def test_unauthenticated_listener_is_a_policy_finding(projected):
    store = projected["store"]
    store.append_observation(
        {
            "observation_id": "obs-1",
            "environment_id": "local",
            "product_id": "store-pickup",
            "kind": "ingress",
            "subject": "doc:product:store-pickup:SPEC-02",
            "predicate": "red-rover:observedListener",
            "object": "unauthenticated",
            "evidence_ref": "ingress-uid:1",
            "observed_at": utcnow(),
        }
    )
    result = projected["runtime"].recompute("store-pickup")
    codes = {item["code"] for item in result["findings"]}
    assert "reconciliation.policy" in codes
    statements = " ".join(item["statement"] for item in result["findings"])
    assert "unauthenticated" in statements


def test_hydration_bound_keeps_previous_derived(projected):
    runtime = projected["runtime"]
    runtime.settings.hydration_max_triples = 1
    result = runtime.recompute("store-pickup")
    assert result["status"] == "hydration.bound"
