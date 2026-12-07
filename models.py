from django.contrib.auth.models import User
from django.db import models


class City(models.Model):
    name = models.CharField(max_length=80, unique=True)
    state = models.CharField(max_length=80)
    code = models.CharField(max_length=10)
    popular = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name}, {self.state}"


class BusOperator(models.Model):
    name = models.CharField(max_length=120, unique=True)
    is_rtc = models.BooleanField(default=False)
    rtc_code = models.CharField(max_length=20, blank=True)
    rtc_full_name = models.CharField(max_length=140, blank=True)
    services_label = models.CharField(max_length=120, blank=True)
    rating = models.FloatField(default=4.2)
    total_ratings = models.IntegerField(default=1200)
    accent_color = models.CharField(max_length=20, default='#D84E55')
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class BusSchedule(models.Model):
    SEAT_CATEGORIES = [
        ('SEATER', 'Seater'),
        ('SLEEPER', 'Sleeper'),
        ('SEATER_SLEEPER', 'Seater + Sleeper'),
    ]

    operator = models.ForeignKey(BusOperator, on_delete=models.CASCADE, related_name='buses')
    bus_name = models.CharField(max_length=150)
    bus_number = models.CharField(max_length=30)
    source = models.ForeignKey(City, on_delete=models.CASCADE, related_name='departures')
    destination = models.ForeignKey(City, on_delete=models.CASCADE, related_name='arrivals')
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    duration_minutes = models.IntegerField()
    next_day_arrival = models.BooleanField(default=False)
    is_ac = models.BooleanField(default=True)
    seat_category = models.CharField(max_length=20, choices=SEAT_CATEGORIES, default='SLEEPER')
    layout_type = models.CharField(max_length=10, default='2+1')
    base_fare = models.IntegerField()
    original_fare = models.IntegerField(default=0)
    rating = models.FloatField(default=4.3)
    rating_count = models.IntegerField(default=250)
    is_primo = models.BooleanField(default=False)
    live_tracking = models.BooleanField(default=True)
    free_cancellation = models.BooleanField(default=False)
    red_deal = models.CharField(max_length=120, blank=True)
    amenities = models.JSONField(default=list)
    total_seats = models.IntegerField(default=30)
    seat_config = models.JSONField(default=dict)

    class Meta:
        ordering = ['departure_time']

    def __str__(self):
        return f"{self.operator.name}: {self.source.name} -> {self.destination.name} ({self.departure_time.strftime('%H:%M')})"

    @property
    def duration_formatted(self):
        hours = self.duration_minutes // 60
        mins = self.duration_minutes % 60
        return f"{hours:02d}h {mins:02d}m"


class RoutePoint(models.Model):
    POINT_TYPES = [
        ('BOARDING', 'Boarding'),
        ('DROPPING', 'Dropping'),
    ]

    bus = models.ForeignKey(BusSchedule, on_delete=models.CASCADE, related_name='points')
    point_type = models.CharField(max_length=10, choices=POINT_TYPES)
    name = models.CharField(max_length=140)
    landmark = models.CharField(max_length=200)
    time = models.CharField(max_length=10)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.point_type} - {self.name} ({self.time})"


class Offer(models.Model):
    DISCOUNT_TYPES = [
        ('FLAT', 'Flat'),
        ('PERCENT', 'Percent'),
    ]

    code = models.CharField(max_length=25, unique=True)
    title = models.CharField(max_length=140)
    category = models.CharField(max_length=20, default='BUS')
    valid_till = models.CharField(max_length=40, default='31 Dec')
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default='FLAT')
    discount_value = models.IntegerField(default=150)
    max_discount = models.IntegerField(default=250)
    min_amount = models.IntegerField(default=400)
    gradient = models.CharField(max_length=160, default='linear-gradient(135deg, #1b4f9c 0%, #3d84d8 100%)')
    badge_text = models.CharField(max_length=30, default='BUS')

    def __str__(self):
        return f"{self.code} - {self.title}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
    ]

    pnr = models.CharField(max_length=20, unique=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='bookings')
    bus = models.ForeignKey(BusSchedule, on_delete=models.CASCADE, related_name='bookings')
    travel_date = models.DateField()
    boarding_point = models.CharField(max_length=160)
    boarding_time = models.CharField(max_length=15)
    dropping_point = models.CharField(max_length=160)
    dropping_time = models.CharField(max_length=15)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    whatsapp_updates = models.BooleanField(default=True)
    free_cancellation_addon = models.BooleanField(default=False)
    insurance_addon = models.BooleanField(default=False)
    promo_code = models.CharField(max_length=25, blank=True)
    base_amount = models.IntegerField(default=0)
    gst_amount = models.IntegerField(default=0)
    addon_amount = models.IntegerField(default=0)
    discount_amount = models.IntegerField(default=0)
    total_amount = models.IntegerField(default=0)
    payment_method = models.CharField(max_length=40, default='UPI')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='CONFIRMED')
    refund_amount = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.pnr} ({self.status})"


class BookedSeat(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='seats')
    bus = models.ForeignKey(BusSchedule, on_delete=models.CASCADE, related_name='booked_seats')
    travel_date = models.DateField()
    seat_code = models.CharField(max_length=10)
    deck = models.CharField(max_length=10, default='Lower')
    seat_fare = models.IntegerField(default=0)
    passenger_name = models.CharField(max_length=100)
    passenger_age = models.IntegerField()
    passenger_gender = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.seat_code} - {self.passenger_name}"


class OwnerAccount(models.Model):
    """BestBus Owner wallet & settlement account where all customer payments are stored."""
    owner_name = models.CharField(max_length=120, default='BestBus Owner')
    business_name = models.CharField(max_length=160, default='BestBus Travels Pvt. Ltd.')
    upi_id = models.CharField(max_length=100, default='owner@bestbus')
    bank_account_name = models.CharField(max_length=120, default='BestBus Owner Account')
    bank_account_number = models.CharField(max_length=40, default='XXXX-XXXX-4821')
    ifsc_code = models.CharField(max_length=20, default='HDFC0001234')
    total_balance = models.IntegerField(default=0)
    total_collected = models.IntegerField(default=0)
    total_refunded = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'BestBus Owner Payment Account'
        verbose_name_plural = 'BestBus Owner Payment Account'

    def __str__(self):
        return f"{self.owner_name} ({self.business_name}) - Balance ₹{self.total_balance}"

    @classmethod
    def get_primary(cls):
        obj, _ = cls.objects.get_or_create(
            id=1,
            defaults={
                'owner_name': 'BestBus Owner',
                'business_name': 'BestBus Travels Pvt. Ltd.',
                'upi_id': 'owner@bestbus',
                'bank_account_name': 'BestBus Owner Account',
                'bank_account_number': 'XXXX-XXXX-4821',
                'ifsc_code': 'HDFC0001234',
            },
        )
        return obj


class PaymentTransaction(models.Model):
    """Complete payment store ledger crediting BestBus Owner for every booking & refund."""
    TXN_TYPES = [
        ('CREDIT', 'Customer Payment (Credit to Owner)'),
        ('REFUND', 'Ticket Cancellation Refund (Debit)'),
    ]
    STATUS_CHOICES = [
        ('SUCCESS', 'Success'),
        ('REFUNDED', 'Refunded'),
        ('FAILED', 'Failed'),
    ]

    transaction_id = models.CharField(max_length=32, unique=True)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='payments')
    owner_account = models.ForeignKey(OwnerAccount, on_delete=models.CASCADE, related_name='transactions')
    customer_name = models.CharField(max_length=120)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=20)
    amount = models.IntegerField()
    payment_method = models.CharField(max_length=40, default='UPI')
    payment_reference = models.CharField(max_length=120, blank=True)
    transaction_type = models.CharField(max_length=15, choices=TXN_TYPES, default='CREDIT')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='SUCCESS')
    settled_to_owner = models.BooleanField(default=True)
    notes = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Payment Transaction'
        verbose_name_plural = 'Payment Store (All Transactions)'

    def __str__(self):
        return f"{self.transaction_id} | {self.transaction_type} ₹{self.amount} ({self.status})"

