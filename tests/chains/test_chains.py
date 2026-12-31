from credit_desk.chains import node


def test_stub_returns_no_steps(ctx):
    assert node({}, ctx) == {"chain_steps": []}
