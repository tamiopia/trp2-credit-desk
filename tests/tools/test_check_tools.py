from credit_desk.preflight import check_tools
from credit_desk.tools.node import TOOLS


def test_check_tools_flags_a_required_field_it_cannot_fill():
    schemas = {name: {"properties": {"borrower": {}}, "required": ["borrower"]} for name in TOOLS.values()}
    schemas["credit_read_desk"] = {"properties": {}}
    schemas["credit_open_desk"] = {"properties": {}}
    schemas["credit_read_page"] = {"properties": {"page": {}}, "required": ["page"]}
    schemas["credit_file_outlook"] = {"properties": {"week": {}, "chances": {}}, "required": ["week", "chances"]}
    lines = check_tools(schemas)
    assert any(l.startswith("FIX") and "credit_file_outlook" in l and "week" in l for l in lines)
    assert lines[-1].startswith("1 problem")


def test_check_tools_names_a_missing_tool():
    lines = check_tools({})
    assert sum(l.startswith("MISSING") for l in lines) == len(TOOLS)
