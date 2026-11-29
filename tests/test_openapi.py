"""The OpenAPI document at /docs is the contract agents read: every endpoint and field described."""

from event_feed.api.app import app

FASTAPI_SCHEMAS = {"HTTPValidationError", "ValidationError"}


def test_every_endpoint_is_documented() -> None:
    paths = app.openapi()["paths"]
    assert {(path, method) for path, ops in paths.items() for method in ops} == {
        ("/health", "get"),
        ("/editions", "get"),
        ("/events", "get"),
        ("/events", "post"),
        ("/events/{event_id}/editions", "post"),
        ("/claims", "get"),
        ("/claims", "post"),
        ("/runs", "post"),
        ("/runs/{run_id}", "patch"),
    }


def test_every_field_has_a_description() -> None:
    schemas = app.openapi()["components"]["schemas"]
    missing = [
        f"{name}.{field}"
        for name, schema in schemas.items()
        if name not in FASTAPI_SCHEMAS
        for field, prop in schema.get("properties", {}).items()
        if not prop.get("description")
    ]
    assert missing == []


def test_read_parameters_are_described() -> None:
    paths = app.openapi()["paths"]
    for path in ("/editions", "/events"):
        params = paths[path]["get"]["parameters"]
        assert params
        for param in params:
            assert param.get("description"), f"{path} ?{param['name']}"
    names = [p["name"] for p in paths["/editions"]["get"]["parameters"]]
    assert names == ["from", "to", "tags", "changed_since"]
