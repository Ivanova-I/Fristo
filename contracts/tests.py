from datetime import date
from django.test import SimpleTestCase
from .models import Contract


class ContractRenewalTest(SimpleTestCase):
    def _make_contract(self, start, first, renewal, notice):
        return Contract(start_date=start,
                        first_term_months=first,
                        renewal_term_months=renewal,
                        notice_period_days=notice, )

    def test_normal_case(self):
        c = self._make_contract(date(2026, 1, 1), 12, 12, 30)
        today = date(2026, 11, 20)
        self.assertEqual(c.term_end(today=today), date(2027, 1, 1))
        self.assertEqual(c.last_day_to_cancel(today=today), date(2026, 12, 2))
        self.assertEqual(c.days_left(today=today), 12)

    def test_start_on_31(self):
        c = self._make_contract(date(2026, 1, 31), 1, 1, 0)
        today = date(2026, 2, 10)
        self.assertEqual(c.term_end(today=today), date(2026, 2, 28))
        self.assertEqual(c.days_left(today=today), 18)

    def test_leap_year_feb(self):
        c = self._make_contract(date(2028, 1, 31), 1, 1, 0)
        today = date(2028, 2, 10)
        self.assertEqual(c.term_end(today=today), date(2028, 2, 29))
        self.assertEqual(c.days_left(today=today), 19)

    def test_deadline_passed(self):
        c = self._make_contract(date(2025, 12, 1), 12, 12, 30)
        today = date(2026, 11, 20)
        self.assertEqual(c.last_day_to_cancel(today=today), date(2027, 11, 1))
        self.assertEqual(c.days_left(today=today), 346)

    def test_no_renewal_expired(self):
        c = self._make_contract(date(2025, 1, 1), 6, None, 30)
        today = date(2026, 11, 20)
        self.assertIsNone(c.last_day_to_cancel(today=today))
        self.assertIsNone(c.days_left(today=today))

    def test_deadline_today(self):
        c = self._make_contract(date(2026, 1, 1), 12, 12, 30)
        today = date(2026, 12, 2)
        self.assertEqual(c.last_day_to_cancel(today=today), date(2026, 12, 2))
        self.assertEqual(c.days_left(today=today), 0)
