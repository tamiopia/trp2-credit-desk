from types import SimpleNamespace as Move

from conftest import desk
from credit_desk.runner import unallocated


def test_unallocated_is_told_before_and_after_the_weeks_moves():
    d = desk(("B01", 5000, 5600), ("B02", 4000, 1000), funds=9000)
    sent = [Move(action="set_limit", subject_id="B02", amount=2500.0), Move(action="send_officer", subject_id="B01", amount=None)]
    assert unallocated(d, sent) == (-600, 900)
    d.funds = None
    assert unallocated(d, sent) is None
