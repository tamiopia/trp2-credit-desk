from credit_desk.tools import map_args


def test_args_follow_the_tools_own_schema():
    schema = {"properties": {"borrower_id": {"type": "string"}, "new_limit": {"type": "number"}, "note": {"type": "string"}}}
    assert map_args(schema, {"borrower": "B04", "limit": 5400, "reason": "steady", "idempotency_key": "k"}) == \
        {"borrower_id": "B04", "new_limit": 5400, "note": "steady"}


def test_outlooks_take_the_array_shape_the_schema_asks_for():
    schema = {"properties": {"outlooks": {"type": "array", "items": {"properties": {"borrower": {}, "chance": {"type": "integer"}}}}}}
    assert map_args(schema, {"chances": {"B01": 12.4, "B02": 80}}) == \
        {"outlooks": [{"borrower": "B01", "chance": 12}, {"borrower": "B02", "chance": 80}]}


def test_unknown_schema_passes_logical_names():
    assert map_args(None, {"borrower": "B01", "idempotency_key": "k"}) == {"borrower": "B01"}
