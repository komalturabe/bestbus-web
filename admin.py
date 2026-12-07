from django.contrib import admin
from .models import (
    BookedSeat,
    Booking,
    BusOperator,
    BusSchedule,
    City,
    Offer,
    OwnerAccount,
    PaymentTransaction,
    RoutePoint,
)

admin.site.site_header = 'BestBus Owner Administration'
admin.site.site_title = 'BestBus Owner Admin'
admin.site.index_title = 'BestBus Payment Store & Booking Management'


@admin.register(OwnerAccount)
class OwnerAccountAdmin(admin.ModelAdmin):
    list_display = ('owner_name', 'business_name', 'upi_id', 'total_balance', 'total_collected', 'total_refunded', 'updated_at')
    readonly_fields = ('total_balance', 'total_collected', 'total_refunded', 'updated_at')


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'booking', 'customer_name', 'customer_phone', 'amount', 'payment_method', 'transaction_type', 'status', 'settled_to_owner', 'created_at')
    list_filter = ('transaction_type', 'status', 'payment_method', 'settled_to_owner', 'created_at')
    search_fields = ('transaction_id', 'booking__pnr', 'customer_name', 'customer_email', 'customer_phone', 'payment_reference')
    readonly_fields = ('created_at',)


class BookedSeatInline(admin.TabularInline):
    model = BookedSeat
    extra = 0


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('pnr', 'bus', 'travel_date', 'contact_phone', 'total_amount', 'payment_method', 'status', 'created_at')
    list_filter = ('status', 'payment_method', 'travel_date')
    search_fields = ('pnr', 'contact_email', 'contact_phone')
    inlines = [BookedSeatInline]


@admin.register(BusSchedule)
class BusScheduleAdmin(admin.ModelAdmin):
    list_display = ('operator', 'source', 'destination', 'departure_time', 'base_fare', 'is_ac', 'is_primo')
    list_filter = ('is_ac', 'is_primo', 'seat_category', 'source', 'destination')
    search_fields = ('operator__name', 'bus_name', 'bus_number')


admin.site.register(City)
admin.site.register(BusOperator)
admin.site.register(RoutePoint)
admin.site.register(Offer)
admin.site.register(BookedSeat)
