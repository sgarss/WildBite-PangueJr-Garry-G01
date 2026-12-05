from decimal import Decimal
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase

from accounts.tests import make_staff, make_student
from menu.models import Category, MenuItem
from orders.models import Order, OrderStatus, OrderStatusHistory, Payment


class AddSampleDataTests(TestCase):
    def setUp(self):
        self.student = make_student()
        self.staff = make_staff()

    def run_command(self, student="student@cit.edu", staff="staff@cit.edu"):
        out = StringIO()
        call_command("add_sample_data", student=student, staff=staff, stdout=out)
        return out.getvalue()

    def test_adds_menu_and_one_order_per_status(self):
        self.run_command()
        self.assertTrue(Category.objects.filter(name="Rice Meals").exists())
        self.assertEqual(MenuItem.objects.count(), 14)
        self.assertFalse(MenuItem.objects.get(name="Beef Tapa with Rice").is_available)
        for status in OrderStatus.values:
            self.assertEqual(Order.objects.filter(user=self.student, status=status).count(), 1)

    def test_orders_follow_the_real_steps(self):
        self.run_command()
        completed = Order.objects.get(status=OrderStatus.COMPLETED)
        self.assertEqual(completed.payment.payment_status, Payment.Status.PAID)
        self.assertEqual(completed.payment.received_by, self.staff)
        self.assertEqual(completed.total_amount, Decimal("110.00"))
        steps = OrderStatusHistory.objects.filter(order=completed).values_list("status", flat=True)
        self.assertEqual(list(steps), OrderStatus.values)
        ready = Order.objects.get(status=OrderStatus.READY)
        self.assertEqual(ready.payment.payment_status, Payment.Status.UNPAID)

    def test_second_run_adds_nothing(self):
        self.run_command()
        counts = (Category.objects.count(), MenuItem.objects.count(), Order.objects.count())
        output = self.run_command()
        self.assertEqual((Category.objects.count(), MenuItem.objects.count(), Order.objects.count()), counts)
        self.assertIn("Nothing to add", output)

    def test_only_missing_statuses_get_orders(self):
        self.run_command()
        Order.objects.filter(status=OrderStatus.READY).delete()
        self.run_command()
        self.assertEqual(Order.objects.count(), 4)
        self.assertEqual(Order.objects.filter(status=OrderStatus.READY).count(), 1)

    def test_existing_items_are_not_changed(self):
        drinks = Category.objects.create(name="Drinks", description="Our drinks")
        MenuItem.objects.create(category=drinks, name="Bottled Water", price=Decimal("20.00"))
        self.run_command()
        self.assertEqual(MenuItem.objects.get(name="Bottled Water").price, Decimal("20.00"))
        self.assertEqual(Category.objects.get(name="Drinks").description, "Our drinks")

    def test_missing_account_stops_the_command(self):
        with self.assertRaisesMessage(CommandError, "No account found for nobody@cit.edu."):
            self.run_command(student="nobody@cit.edu")
        self.assertFalse(MenuItem.objects.exists())

    def test_wrong_role_stops_the_command(self):
        with self.assertRaisesMessage(CommandError, "staff@cit.edu is not a Student account."):
            self.run_command(student="staff@cit.edu", staff="staff@cit.edu")
        with self.assertRaisesMessage(CommandError, "student@cit.edu is not a Staff account."):
            self.run_command(student="student@cit.edu", staff="student@cit.edu")
