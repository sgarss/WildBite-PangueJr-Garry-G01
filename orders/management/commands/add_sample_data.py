from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from menu.models import Category, MenuItem
from orders import services
from orders.models import Order, OrderStatus

# Category name -> (description, [(item name, description, price, available)])
SAMPLE_MENU = {
    "Rice Meals": ("Served with steamed rice", [
        ("Chicken Adobo with Rice", "Chicken braised in soy sauce and vinegar", "75.00", True),
        ("Pork Sisig with Rice", "Sizzling chopped pork with egg", "85.00", True),
        ("Fried Chicken with Rice", "Crispy fried chicken leg quarter", "80.00", True),
        ("Beef Tapa with Rice", "Sweet cured beef with fried egg", "90.00", False),
    ]),
    "Snacks": ("Quick bites between classes", [
        ("Pancit Canton", "Stir-fried noodles with vegetables", "35.00", True),
        ("Siomai (4 pcs)", "Steamed pork dumplings with soy-calamansi", "30.00", True),
        ("Lumpia Shanghai (5 pcs)", "Fried spring rolls with sweet chili sauce", "35.00", True),
        ("Turon", "Fried banana roll with caramel", "15.00", True),
    ]),
    "Desserts": ("Something sweet", [
        ("Leche Flan", "Caramel custard", "30.00", True),
        ("Halo-Halo", "Shaved ice with sweet beans, fruits and ube", "55.00", True),
        ("Buko Pandan", "Young coconut and pandan jelly in cream", "35.00", True),
    ]),
    "Drinks": ("Cold and hot drinks", [
        ("Bottled Water", "500 mL", "15.00", True),
        ("Iced Coffee", "Sweet iced coffee with milk", "40.00", True),
        ("Calamansi Juice", "Fresh calamansi with honey", "25.00", True),
    ]),
}

# One sample order for each status the student doesn't have yet
SAMPLE_ORDERS = [
    (OrderStatus.PENDING, {"Chicken Adobo with Rice": 1, "Bottled Water": 1}),
    (OrderStatus.PREPARING, {"Pancit Canton": 2, "Calamansi Juice": 1}),
    (OrderStatus.READY, {"Pork Sisig with Rice": 1, "Iced Coffee": 1}),
    (OrderStatus.COMPLETED, {"Fried Chicken with Rice": 1, "Leche Flan": 1}),
]

STATUS_STEPS = [OrderStatus.PENDING, OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.COMPLETED]


class Command(BaseCommand):
    help = "Adds sample menu items and orders for the demo accounts. Safe to run more than once."

    def add_arguments(self, parser):
        parser.add_argument("--student", required=True, help="Email of the student account")
        parser.add_argument("--staff", required=True, help="Email of the staff account")

    def handle(self, *args, **options):
        student = self.get_account(options["student"], User.Role.STUDENT)
        staff = self.get_account(options["staff"], User.Role.STAFF)

        try:
            with transaction.atomic():
                added_menu = self.add_menu()
                added_orders = self.add_orders(student, staff)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))

        if not added_menu and not added_orders:
            self.stdout.write("Nothing to add. Sample data is already there.")
        self.stdout.write(self.style.SUCCESS(
            f"Done: {len(added_menu)} menu entries and {len(added_orders)} orders added."
        ))

    def get_account(self, email, role):
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            raise CommandError(f"No account found for {email}.")
        if user.role != role:
            raise CommandError(f"{email} is not a {role.label} account.")
        return user

    def add_menu(self):
        added = []
        for category_name, (category_description, items) in SAMPLE_MENU.items():
            category, created = Category.objects.get_or_create(
                name=category_name, defaults={"description": category_description}
            )
            if created:
                added.append(category_name)
                self.stdout.write(f"Added category: {category_name}")
            for name, description, price, available in items:
                # Existing items keep their current price and details
                _, created = MenuItem.objects.get_or_create(
                    name=name,
                    defaults={
                        "category": category,
                        "description": description,
                        "price": Decimal(price),
                        "is_available": available,
                    },
                )
                if created:
                    added.append(name)
                    self.stdout.write(f"Added item: {name} ({category_name}, P{price})")
        return added

    def add_orders(self, student, staff):
        added = []
        for status, lines in SAMPLE_ORDERS:
            if Order.objects.filter(user=student, status=status).exists():
                continue
            quantities = {MenuItem.objects.get(name=name).pk: qty for name, qty in lines.items()}
            order = services.place_order(student, quantities)
            # Move it forward the same way staff would
            for _ in range(STATUS_STEPS.index(status)):
                if order.next_status == OrderStatus.COMPLETED:
                    services.record_payment(order, staff)
                order = services.advance_status(order, staff)
            added.append(order)
            self.stdout.write(f"Added order: {order.order_number} ({order.get_status_display()}, P{order.total_amount})")
        return added
