import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import lens
class Checks(unittest.TestCase):
    def test_reference_window_does_not_hide_source_disagreement(self):
        t=datetime(2026,12,4,tzinfo=timezone.utc);ref=Decimal('10.10')
        for amt,stamp,age,want in [('10.100',t.isoformat(),10,'recent_reference'),('10.10',t.isoformat(),86401,'aged_reference'),('10.12',t.isoformat(),10,'source_mismatch'),('10.10',(t-timedelta(seconds=1)).isoformat(),10,'source_mismatch'),(None,t.isoformat(),10,'comparison_unavailable')]:
            with self.subTest(want=want):self.assertEqual(lens.classify(amt,stamp,ref,t,t+timedelta(seconds=age)),want)
