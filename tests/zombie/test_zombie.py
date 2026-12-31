from credit_desk.zombie import node


def test_stub_flags_nothing(ctx):
    assert node({}, ctx) == {"zombies": []}
