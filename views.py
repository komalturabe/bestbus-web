import csv
import datetime
import json
import random
import string
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import BookedSeat, Booking, BusOperator, BusSchedule, City, Offer, OwnerAccount, PaymentTransaction
from .seed import POPULAR_CORRIDORS, generate_schedules_for_pair


SAMPLE_REVIEWS = [
    {"user": "Arjun Mehta", "rating": 5.0, "date": "2 days ago", "comment": "Super punctual departure and very clean sleeper berths. Staff was polite and helpful."},
    {"user": "Sneha Nair", "rating": 4.6, "date": "5 days ago", "comment": "Safe overnight journey for solo women travellers. Live tracking link worked accurately."},
    {"user": "Karthik Reddy", "rating": 4.5, "date": "1 week ago", "comment": "Smooth Volvo suspension, charging ports worked well, reached 10 mins ahead of schedule."},
    {"user": "Priya Sharma", "rating": 4.2, "date": "2 weeks ago", "comment": "Good blankets and water bottle provided. Rest stop was clean and hygienic."},
]


def parse_date(date_str):
    today = timezone.localdate()
    if not date_str:
        return today
    try:
        parsed = datetime.date.fromisoformat(date_str)
        return parsed
    except ValueError:
        return today


def get_booked_seat_codes(bus, travel_date):
    """Return dict of seat_code -> gender for confirmed bookings on this bus & date."""
    booked = {}
    # Include deterministic prebooked seats from seat_config
    decks = bus.seat_config.get('decks', {})
    for deck_data in decks.values():
        for seat in deck_data.get('seats', []):
            if seat.get('prebooked'):
                booked[seat['code']] = 'Booked'

    # Overlay live confirmed bookings from SQLite
    db_seats = BookedSeat.objects.filter(
        bus=bus,
        travel_date=travel_date,
        booking__status='CONFIRMED',
    ).values('seat_code', 'passenger_gender')
    for row in db_seats:
        booked[row['seat_code']] = row['passenger_gender']
    return booked


def compute_bus_availability(bus, travel_date):
    booked_map = get_booked_seat_codes(bus, travel_date)
    decks = bus.seat_config.get('decks', {})
    available = 0
    window_avail = 0
    single_avail = 0
    ladies_avail = 0
    for deck_data in decks.values():
        for seat in deck_data.get('seats', []):
            if seat['code'] not in booked_map:
                available += 1
                if seat.get('is_window'):
                    window_avail += 1
                if seat.get('is_single'):
                    single_avail += 1
                if seat.get('ladies_only'):
                    ladies_avail += 1
    return {
        'available': available,
        'window_avail': window_avail,
        'single_avail': single_avail,
        'ladies_avail': ladies_avail,
    }


def home(request):
    today = timezone.localdate()
    tomorrow = today + datetime.timedelta(days=1)
    cities = list(City.objects.all().values('id', 'name', 'state', 'code'))
    offers = Offer.objects.all()
    rtcs = BusOperator.objects.filter(is_rtc=True).order_by('-rating')

    popular_routes = []
    for src, dst, dur, price in POPULAR_CORRIDORS[:8]:
        popular_routes.append({
            'source': src,
            'destination': dst,
            'duration': f"{dur // 60}h {dur % 60:02d}m",
            'price': price,
        })

    # Attach default route for each RTC card click
    rtc_default_routes = {
        'APSRTC': ('Hyderabad', 'Vijayawada'),
        'TSRTC': ('Hyderabad', 'Bangalore'),
        'KSRTC': ('Bangalore', 'Mysore'),
        'MSRTC': ('Mumbai', 'Pune'),
        'RSRTC': ('Delhi', 'Jaipur'),
        'UPSRTC': ('Delhi', 'Lucknow'),
        'GSRTC': ('Ahmedabad', 'Surat'),
        'TNSTC': ('Chennai', 'Coimbatore'),
    }
    rtc_cards = []
    for rtc in rtcs:
        src_name, dst_name = rtc_default_routes.get(rtc.rtc_code, ('Bangalore', 'Hyderabad'))
        rtc_cards.append({
            'operator': rtc,
            'default_from': src_name,
            'default_to': dst_name,
        })

    faqs = [
        ("Can I track the location of my booked bus online?",
         "Yes! Look for the 'Live Tracking' badge while booking. Once your journey begins, BestBus sends a live GPS tracking link via SMS and WhatsApp so you and your family can track the bus in real time."),
        ("What are the advantages of purchasing a bus ticket with BestBus?",
         "You get instant seat selection across Lower & Upper decks, zero hidden fees, Primo top-rated on-time buses, verified boarding point landmarks, exclusive coupon discounts, and 24/7 customer support."),
        ("Do I need to create an account on the BestBus site to book my bus ticket?",
         "No, you can complete a quick guest booking with just your mobile number and email address. Creating a free account lets you access all your trips and faster 1-click checkouts in one place."),
        ("How do I cancel or reschedule my bus ticket?",
         "Click 'Manage Booking' in the top bar, enter your PNR number (e.g. BB1234567), and choose either Cancel Ticket for an instant refund estimate or Reschedule to move your travel date."),
        ("What is the 'Booking for Women' option?",
         "Enabling 'Booking for Women' highlights women-friendly buses, top-rated operators, and dedicated ladies-reserved seats for a comfortable and safe journey."),
    ]

    context = {
        'today': today.isoformat(),
        'tomorrow': tomorrow.isoformat(),
        'cities_json': json.dumps(cities),
        'offers': offers,
        'rtc_cards': rtc_cards,
        'popular_routes': popular_routes,
        'faqs': faqs,
    }
    return render(request, 'booking/home.html', context)


def search_buses(request):
    from_query = request.GET.get('from', 'Bangalore').strip()
    to_query = request.GET.get('to', 'Hyderabad').strip()
    date_str = request.GET.get('date', '')
    women_mode = request.GET.get('women', '0') == '1'
    rtc_filter = request.GET.get('rtc', '').strip()

    travel_date = parse_date(date_str)
    prev_date = (travel_date - datetime.timedelta(days=1)).isoformat()
    next_date = (travel_date + datetime.timedelta(days=1)).isoformat()
    today = timezone.localdate()

    source_city = City.objects.filter(name__iexact=from_query).first()
    if not source_city:
        source_city = City.objects.filter(name__icontains=from_query).first()
    dest_city = City.objects.filter(name__iexact=to_query).first()
    if not dest_city:
        dest_city = City.objects.filter(name__icontains=to_query).first()

    buses_payload = []
    operators_set = set()
    amenities_set = set()

    if source_city and dest_city and source_city.id != dest_city.id:
        # Ensure schedules exist for ANY city pair in India!
        if not BusSchedule.objects.filter(source=source_city, destination=dest_city).exists():
            rng = random.Random(f"{source_city.name}-{dest_city.name}")
            generate_schedules_for_pair(
                source_city,
                dest_city,
                duration_mins=rng.choice([240, 330, 420, 540, 620]),
                base_price=rng.choice([499, 649, 799, 899, 1049]),
            )

        schedules = BusSchedule.objects.filter(
            source=source_city,
            destination=dest_city,
        ).select_related('operator').prefetch_related('points')

        for bus in schedules:
            avail = compute_bus_availability(bus, travel_date)
            dep_hour = bus.departure_time.hour
            arr_hour = bus.arrival_time.hour
            boarding_pts = [p for p in bus.points.all() if p.point_type == 'BOARDING']
            dropping_pts = [p for p in bus.points.all() if p.point_type == 'DROPPING']
            operators_set.add(bus.operator.name)
            for am in bus.amenities:
                amenities_set.add(am)

            buses_payload.append({
                'id': bus.id,
                'operator': bus.operator.name,
                'is_rtc': bus.operator.is_rtc,
                'rtc_code': bus.operator.rtc_code,
                'bus_name': bus.bus_name,
                'bus_number': bus.bus_number,
                'departure': bus.departure_time.strftime('%H:%M'),
                'departure_hour': dep_hour,
                'departure_mins': bus.departure_time.hour * 60 + bus.departure_time.minute,
                'arrival': bus.arrival_time.strftime('%H:%M'),
                'arrival_hour': arr_hour,
                'arrival_mins': bus.arrival_time.hour * 60 + bus.arrival_time.minute,
                'duration': bus.duration_formatted,
                'duration_minutes': bus.duration_minutes,
                'next_day': bus.next_day_arrival,
                'is_ac': bus.is_ac,
                'seat_category': bus.seat_category,
                'layout_type': bus.layout_type,
                'base_fare': bus.base_fare,
                'original_fare': bus.original_fare,
                'rating': bus.rating,
                'rating_count': bus.rating_count,
                'is_primo': bus.is_primo,
                'live_tracking': bus.live_tracking,
                'free_cancellation': bus.free_cancellation,
                'red_deal': bus.red_deal,
                'amenities': bus.amenities,
                'available_seats': avail['available'],
                'window_seats': avail['window_avail'],
                'single_seats': avail['single_avail'],
                'ladies_seats': avail['ladies_avail'],
                'first_boarding': boarding_pts[0].name if boarding_pts else source_city.name,
                'first_dropping': dropping_pts[-1].name if dropping_pts else dest_city.name,
            })

    # Build 7-day date strip around travel_date
    date_strip = []
    start_day = max(today, travel_date - datetime.timedelta(days=2))
    for i in range(7):
        d = start_day + datetime.timedelta(days=i)
        date_strip.append({
            'iso': d.isoformat(),
            'day_name': d.strftime('%a'),
            'day_num': d.strftime('%d %b'),
            'active': d == travel_date,
        })

    cities = list(City.objects.all().values('id', 'name', 'state', 'code'))

    context = {
        'from_city': source_city.name if source_city else from_query,
        'to_city': dest_city.name if dest_city else to_query,
        'travel_date': travel_date.isoformat(),
        'travel_date_display': travel_date.strftime('%d %b %Y, %a'),
        'prev_date': prev_date,
        'next_date': next_date,
        'today': today.isoformat(),
        'women_mode': women_mode,
        'rtc_filter': rtc_filter,
        'date_strip': date_strip,
        'buses_json': json.dumps(buses_payload),
        'buses_count': len(buses_payload),
        'operators_list': sorted(operators_set),
        'amenities_list': sorted(amenities_set),
        'cities_json': json.dumps(cities),
        'same_city_error': bool(source_city and dest_city and source_city.id == dest_city.id),
        'invalid_city_error': not (source_city and dest_city),
    }
    return render(request, 'booking/search.html', context)


@require_GET
def api_cities(request):
    q = request.GET.get('q', '').strip()
    qs = City.objects.all()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(state__icontains=q) | Q(code__icontains=q))
    data = list(qs[:12].values('id', 'name', 'state', 'code'))
    return JsonResponse({'cities': data})


@require_GET
def api_bus_seats(request, bus_id):
    bus = get_object_or_404(BusSchedule.objects.select_related('operator', 'source', 'destination'), id=bus_id)
    travel_date = parse_date(request.GET.get('date', ''))
    booked_map = get_booked_seat_codes(bus, travel_date)

    decks_out = {}
    unique_fares = set()
    for deck_key, deck_data in bus.seat_config.get('decks', {}).items():
        seats_out = []
        for seat in deck_data.get('seats', []):
            code = seat['code']
            is_booked = code in booked_map
            booked_gender = booked_map.get(code, '')
            if not is_booked:
                unique_fares.add(seat['fare'])
            seats_out.append({
                'code': code,
                'deck': seat['deck'],
                'row': seat['row'],
                'col': seat['col'],
                'type': seat['type'],
                'fare': seat['fare'],
                'is_window': seat.get('is_window', False),
                'is_single': seat.get('is_single', False),
                'ladies_only': seat.get('ladies_only', False),
                'is_booked': is_booked,
                'booked_gender': booked_gender,
            })
        decks_out[deck_key] = {
            'label': deck_data['label'],
            'cols': deck_data['cols'],
            'rows': deck_data['rows'],
            'layout': deck_data['layout'],
            'seats': seats_out,
        }

    boarding = list(bus.points.filter(point_type='BOARDING').values('id', 'name', 'landmark', 'time'))
    dropping = list(bus.points.filter(point_type='DROPPING').values('id', 'name', 'landmark', 'time'))

    return JsonResponse({
        'bus_id': bus.id,
        'operator': bus.operator.name,
        'bus_name': bus.bus_name,
        'source': bus.source.name,
        'destination': bus.destination.name,
        'departure': bus.departure_time.strftime('%H:%M'),
        'arrival': bus.arrival_time.strftime('%H:%M'),
        'duration': bus.duration_formatted,
        'travel_date': travel_date.isoformat(),
        'decks': decks_out,
        'fares': sorted(unique_fares),
        'boarding_points': boarding,
        'dropping_points': dropping,
        'amenities': bus.amenities,
        'reviews': SAMPLE_REVIEWS,
        'cancellation_policy': [
            {'window': 'More than 24 hrs before departure', 'charge': '10% cancellation fee'},
            {'window': 'Between 12 to 24 hrs before departure', 'charge': '25% cancellation fee'},
            {'window': 'Between 6 to 12 hrs before departure', 'charge': '50% cancellation fee'},
            {'window': 'Less than 6 hrs before departure', 'charge': 'No refund (100% fee)'},
        ],
    })


def checkout_page(request):
    bus_id = request.GET.get('bus_id')
    date_str = request.GET.get('date', '')
    seats_str = request.GET.get('seats', '')
    boarding = request.GET.get('boarding', '')
    boarding_time = request.GET.get('boarding_time', '')
    dropping = request.GET.get('dropping', '')
    dropping_time = request.GET.get('dropping_time', '')

    if not bus_id or not seats_str:
        return redirect('home')

    bus = get_object_or_404(BusSchedule.objects.select_related('operator', 'source', 'destination'), id=bus_id)
    travel_date = parse_date(date_str)
    requested_codes = [s.strip().upper() for s in seats_str.split(',') if s.strip()][:6]

    booked_map = get_booked_seat_codes(bus, travel_date)
    seat_lookup = {}
    for deck_data in bus.seat_config.get('decks', {}).values():
        for seat in deck_data.get('seats', []):
            seat_lookup[seat['code'].upper()] = seat

    selected_seats = []
    base_total = 0
    for code in requested_codes:
        info = seat_lookup.get(code)
        if info and code not in booked_map:
            selected_seats.append(info)
            base_total += info['fare']

    if not selected_seats:
        return redirect(f"/search/?from={bus.source.name}&to={bus.destination.name}&date={travel_date.isoformat()}")

    gst_amount = round(base_total * 0.05)
    offers = Offer.objects.all()

    if not boarding:
        bp = bus.points.filter(point_type='BOARDING').first()
        if bp:
            boarding, boarding_time = bp.name, bp.time
    if not dropping:
        dp = bus.points.filter(point_type='DROPPING').last()
        if dp:
            dropping, dropping_time = dp.name, dp.time

    context = {
        'bus': bus,
        'travel_date': travel_date.isoformat(),
        'travel_date_display': travel_date.strftime('%d %b %Y, %a'),
        'selected_seats': selected_seats,
        'selected_seats_json': json.dumps(selected_seats),
        'boarding': boarding,
        'boarding_time': boarding_time or bus.departure_time.strftime('%H:%M'),
        'dropping': dropping,
        'dropping_time': dropping_time or bus.arrival_time.strftime('%H:%M'),
        'base_total': base_total,
        'gst_amount': gst_amount,
        'grand_total': base_total + gst_amount,
        'offers': offers,
    }
    return render(request, 'booking/checkout.html', context)


@require_POST
def api_validate_promo(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'valid': False, 'message': 'Invalid request'}, status=400)

    code = payload.get('code', '').strip().upper()
    amount = int(payload.get('amount', 0))
    offer = Offer.objects.filter(code__iexact=code).first()
    if not offer:
        return JsonResponse({'valid': False, 'message': f"Coupon '{code}' is not valid."})
    if amount < offer.min_amount:
        return JsonResponse({
            'valid': False,
            'message': f"Minimum booking amount of ₹{offer.min_amount} required for {offer.code}.",
        })

    if offer.discount_type == 'PERCENT':
        discount = min(offer.max_discount, round(amount * offer.discount_value / 100))
    else:
        discount = min(offer.max_discount, offer.discount_value)

    return JsonResponse({
        'valid': True,
        'code': offer.code,
        'discount': discount,
        'message': f"Yay! Coupon {offer.code} applied — you saved ₹{discount}!",
    })


def generate_pnr():
    while True:
        pnr = 'BB' + ''.join(random.choices(string.digits, k=7))
        if not Booking.objects.filter(pnr=pnr).exists():
            return pnr


def generate_txn_id():
    while True:
        tid = 'BBPAY' + ''.join(random.choices(string.digits, k=8))
        if not PaymentTransaction.objects.filter(transaction_id=tid).exists():
            return tid


@require_POST
def api_create_booking(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON payload'}, status=400)

    bus_id = data.get('bus_id')
    travel_date = parse_date(data.get('travel_date', ''))
    passengers = data.get('passengers', [])
    contact_email = data.get('email', '').strip()
    contact_phone = data.get('phone', '').strip()
    boarding_point = data.get('boarding_point', '').strip()
    boarding_time = data.get('boarding_time', '').strip()
    dropping_point = data.get('dropping_point', '').strip()
    dropping_time = data.get('dropping_time', '').strip()
    whatsapp_updates = bool(data.get('whatsapp_updates', True))
    free_cancel_addon = bool(data.get('free_cancellation_addon', False))
    insurance_addon = bool(data.get('insurance_addon', False))
    promo_code = data.get('promo_code', '').strip().upper()
    payment_method = data.get('payment_method', 'UPI').strip()
    payment_reference = data.get('payment_reference', '').strip() or f"{payment_method} Direct"

    if not bus_id or not passengers or not contact_email or not contact_phone:
        return JsonResponse({'ok': False, 'error': 'Please fill in all required passenger and contact details.'}, status=400)

    bus = get_object_or_404(BusSchedule, id=bus_id)
    seat_lookup = {}
    for deck_data in bus.seat_config.get('decks', {}).values():
        for seat in deck_data.get('seats', []):
            seat_lookup[seat['code'].upper()] = seat

    with transaction.atomic():
        booked_map = get_booked_seat_codes(bus, travel_date)
        validated_passengers = []
        base_amount = 0

        for p in passengers:
            code = str(p.get('seat_code', '')).upper()
            name = str(p.get('name', '')).strip()
            age = int(p.get('age', 0) or 0)
            gender = str(p.get('gender', 'Male')).strip()

            if not name or age < 1 or age > 110:
                return JsonResponse({'ok': False, 'error': f"Enter valid name and age for seat {code}."}, status=400)
            if code not in seat_lookup:
                return JsonResponse({'ok': False, 'error': f"Seat {code} does not exist on this bus."}, status=400)
            if code in booked_map:
                return JsonResponse({'ok': False, 'error': f"Sorry! Seat {code} was just booked. Please select another seat."}, status=409)

            seat_info = seat_lookup[code]
            base_amount += seat_info['fare']
            validated_passengers.append({
                'code': code,
                'deck': seat_info['deck'],
                'fare': seat_info['fare'],
                'name': name,
                'age': age,
                'gender': gender,
            })

        gst_amount = round(base_amount * 0.05)
        addon_amount = (49 * len(validated_passengers) if free_cancel_addon else 0) + (15 * len(validated_passengers) if insurance_addon else 0)

        discount_amount = 0
        applied_code = ''
        if promo_code:
            offer = Offer.objects.filter(code__iexact=promo_code).first()
            if offer and base_amount >= offer.min_amount:
                applied_code = offer.code
                if offer.discount_type == 'PERCENT':
                    discount_amount = min(offer.max_discount, round(base_amount * offer.discount_value / 100))
                else:
                    discount_amount = min(offer.max_discount, offer.discount_value)

        total_amount = max(0, base_amount + gst_amount + addon_amount - discount_amount)

        booking = Booking.objects.create(
            pnr=generate_pnr(),
            user=request.user if request.user.is_authenticated else None,
            bus=bus,
            travel_date=travel_date,
            boarding_point=boarding_point or bus.source.name,
            boarding_time=boarding_time or bus.departure_time.strftime('%H:%M'),
            dropping_point=dropping_point or bus.destination.name,
            dropping_time=dropping_time or bus.arrival_time.strftime('%H:%M'),
            contact_email=contact_email,
            contact_phone=contact_phone,
            whatsapp_updates=whatsapp_updates,
            free_cancellation_addon=free_cancel_addon,
            insurance_addon=insurance_addon,
            promo_code=applied_code,
            base_amount=base_amount,
            gst_amount=gst_amount,
            addon_amount=addon_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            payment_method=payment_method,
            status='CONFIRMED',
        )

        BookedSeat.objects.bulk_create([
            BookedSeat(
                booking=booking,
                bus=bus,
                travel_date=travel_date,
                seat_code=vp['code'],
                deck=vp['deck'],
                seat_fare=vp['fare'],
                passenger_name=vp['name'],
                passenger_age=vp['age'],
                passenger_gender=vp['gender'],
            )
            for vp in validated_passengers
        ])

        # Store payment directly into BestBus Owner Payment Store & credit Owner Account
        owner_account = OwnerAccount.get_primary()
        owner_account.total_balance += total_amount
        owner_account.total_collected += total_amount
        owner_account.save(update_fields=['total_balance', 'total_collected', 'updated_at'])

        primary_customer_name = validated_passengers[0]['name']
        txn = PaymentTransaction.objects.create(
            transaction_id=generate_txn_id(),
            booking=booking,
            owner_account=owner_account,
            customer_name=primary_customer_name,
            customer_email=contact_email,
            customer_phone=contact_phone,
            amount=total_amount,
            payment_method=payment_method,
            payment_reference=payment_reference,
            transaction_type='CREDIT',
            status='SUCCESS',
            settled_to_owner=True,
            notes=f"Ticket {booking.pnr} ({bus.source.name} -> {bus.destination.name}, {len(validated_passengers)} seat(s)) credited to {owner_account.owner_name}",
        )

    # Track recent bookings in session so guest users see their bookings too!
    recent = request.session.get('recent_pnrs', [])
    if booking.pnr not in recent:
        recent.insert(0, booking.pnr)
        request.session['recent_pnrs'] = recent[:10]

    return JsonResponse({
        'ok': True,
        'pnr': booking.pnr,
        'transaction_id': txn.transaction_id,
        'redirect_url': f"/ticket/{booking.pnr}/",
    })


def ticket_detail(request, pnr):
    booking = get_object_or_404(
        Booking.objects.select_related('bus', 'bus__operator', 'bus__source', 'bus__destination').prefetch_related('seats'),
        pnr__iexact=pnr,
    )
    return render(request, 'booking/ticket.html', {'booking': booking})


def manage_booking(request):
    pnr_query = request.GET.get('pnr', '').strip().upper()
    phone_query = request.GET.get('phone', '').strip()
    found_booking = None
    search_error = ''

    if pnr_query:
        qs = Booking.objects.select_related('bus', 'bus__operator', 'bus__source', 'bus__destination').prefetch_related('seats')
        found_booking = qs.filter(pnr__iexact=pnr_query).first()
        if found_booking and phone_query:
            if phone_query not in found_booking.contact_phone and phone_query.lower() != found_booking.contact_email.lower():
                found_booking = None
                search_error = 'Phone number or email does not match this PNR.'
        elif not found_booking:
            search_error = f"No booking found with PNR '{pnr_query}'. Please check and try again."

    recent_pnrs = request.session.get('recent_pnrs', [])
    recent_qs = Booking.objects.select_related('bus', 'bus__operator', 'bus__source', 'bus__destination').prefetch_related('seats')
    if request.user.is_authenticated:
        user_bookings = recent_qs.filter(Q(user=request.user) | Q(pnr__in=recent_pnrs)).distinct()[:12]
    elif recent_pnrs:
        user_bookings = recent_qs.filter(pnr__in=recent_pnrs)[:12]
    else:
        user_bookings = recent_qs.all()[:8]

    return render(request, 'booking/manage.html', {
        'pnr_query': pnr_query,
        'phone_query': phone_query,
        'found_booking': found_booking,
        'search_error': search_error,
        'recent_bookings': user_bookings,
        'today': timezone.localdate().isoformat(),
    })


@require_POST
def api_cancel_booking(request, pnr):
    booking = get_object_or_404(Booking.objects.select_related('bus', 'bus__source', 'bus__destination').prefetch_related('seats'), pnr__iexact=pnr)
    if booking.status == 'CANCELLED':
        return JsonResponse({'ok': False, 'error': 'This ticket is already cancelled.'}, status=400)

    refund_pct = 1.0 if booking.free_cancellation_addon else 0.85
    refund = round(booking.total_amount * refund_pct)

    with transaction.atomic():
        booking.status = 'CANCELLED'
        booking.refund_amount = refund
        booking.save(update_fields=['status', 'refund_amount'])

        owner_account = OwnerAccount.get_primary()
        owner_account.total_balance = max(0, owner_account.total_balance - refund)
        owner_account.total_refunded += refund
        owner_account.save(update_fields=['total_balance', 'total_refunded', 'updated_at'])

        first_seat = booking.seats.first()
        cust_name = first_seat.passenger_name if first_seat else booking.contact_email
        PaymentTransaction.objects.create(
            transaction_id=generate_txn_id(),
            booking=booking,
            owner_account=owner_account,
            customer_name=cust_name,
            customer_email=booking.contact_email,
            customer_phone=booking.contact_phone,
            amount=refund,
            payment_method=booking.payment_method,
            payment_reference=f"Refund for {booking.pnr}",
            transaction_type='REFUND',
            status='REFUNDED',
            settled_to_owner=True,
            notes=f"Cancellation refund ({int(refund_pct * 100)}%) debited from {owner_account.owner_name}",
        )

    return JsonResponse({
        'ok': True,
        'pnr': booking.pnr,
        'refund_amount': refund,
        'message': f"Ticket {booking.pnr} cancelled successfully. Refund of ₹{refund} initiated.",
    })


@require_POST
def api_reschedule_booking(request, pnr):
    booking = get_object_or_404(Booking.objects.prefetch_related('seats'), pnr__iexact=pnr)
    if booking.status == 'CANCELLED':
        return JsonResponse({'ok': False, 'error': 'Cannot reschedule a cancelled ticket.'}, status=400)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid request'}, status=400)

    new_date = parse_date(data.get('new_date', ''))
    if new_date < timezone.localdate():
        return JsonResponse({'ok': False, 'error': 'Please choose today or a future date.'}, status=400)

    booked_on_new = get_booked_seat_codes(booking.bus, new_date)
    seat_codes = [s.seat_code for s in booking.seats.all()]
    conflicts = [c for c in seat_codes if c in booked_on_new]
    if conflicts:
        return JsonResponse({
            'ok': False,
            'error': f"Seat(s) {', '.join(conflicts)} are already booked on {new_date.isoformat()}. Try another date.",
        }, status=409)

    booking.travel_date = new_date
    booking.save(update_fields=['travel_date'])
    booking.seats.update(travel_date=new_date)

    return JsonResponse({
        'ok': True,
        'new_date': new_date.isoformat(),
        'message': f"Ticket {booking.pnr} rescheduled to {new_date.strftime('%d %b %Y')}!",
    })


@require_POST
def api_auth_register(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid request'}, status=400)

    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or len(password) < 4:
        return JsonResponse({'ok': False, 'error': 'Enter name, valid email, and password (min 4 chars).'}, status=400)
    if User.objects.filter(username=email).exists():
        return JsonResponse({'ok': False, 'error': 'An account with this email already exists. Please sign in.'}, status=400)

    user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
    login(request, user)
    return JsonResponse({'ok': True, 'name': user.first_name, 'email': user.email})


@require_POST
def api_auth_login(request):
    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid request'}, status=400)

    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    user = authenticate(request, username=email, password=password)
    if not user:
        return JsonResponse({'ok': False, 'error': 'Invalid email or password.'}, status=401)
    login(request, user)
    return JsonResponse({'ok': True, 'name': user.first_name or user.username, 'email': user.email})


@require_POST
def api_auth_logout(request):
    logout(request)
    return JsonResponse({'ok': True})


def trains_page(request):
    trains = [
        {"number": "12786", "name": "Kacheguda Express", "from": "Bangalore (SBC)", "to": "Hyderabad (KCG)", "dep": "18:20", "arr": "05:40", "dur": "11h 20m", "classes": [("SL", 395, "AVL 42"), ("3A", 1045, "AVL 18"), ("2A", 1490, "AVL 6")]},
        {"number": "20704", "name": "Vande Bharat Express", "from": "Yesvantpur (YPR)", "to": "Kacheguda (KCG)", "dep": "14:45", "arr": "23:15", "dur": "08h 30m", "classes": [("CC", 1540, "AVL 64"), ("EC", 2865, "AVL 12")]},
        {"number": "12124", "name": "Deccan Queen Express", "from": "Pune (PUNE)", "to": "Mumbai (CSMT)", "dep": "07:15", "arr": "10:25", "dur": "03h 10m", "classes": [("2S", 115, "AVL 88"), ("CC", 390, "AVL 25"), ("EV", 1220, "AVL 9")]},
        {"number": "12015", "name": "Ajmer Shatabdi", "from": "New Delhi (NDLS)", "to": "Jaipur (JP)", "dep": "06:10", "arr": "10:40", "dur": "04h 30m", "classes": [("CC", 865, "AVL 51"), ("EC", 1620, "AVL 14")]},
        {"number": "12608", "name": "Lalbagh Superfast", "from": "Bangalore (SBC)", "to": "Chennai (MAS)", "dep": "06:20", "arr": "12:15", "dur": "05h 55m", "classes": [("2S", 160, "AVL 72"), ("CC", 575, "AVL 31")]},
    ]
    return render(request, 'booking/trains.html', {'trains': trains, 'today': timezone.localdate().isoformat()})


def cabs_page(request):
    vehicles = [
        {"name": "Dzire / Etios Sedan", "seats": "4 Seater + 2 Bags", "ac": "AC", "rate_km": 13, "base": 1499, "tag": "Most Popular"},
        {"name": "Innova Crysta SUV", "seats": "6/7 Seater + 4 Bags", "ac": "AC", "rate_km": 19, "base": 2499, "tag": "Family Comfort"},
        {"name": "Force Tempo Traveller", "seats": "12 Seater + Pushback", "ac": "AC", "rate_km": 26, "base": 3999, "tag": "Group Outstation"},
        {"name": "Luxury Mini Bus (20 Seater)", "seats": "20 Seater Coach", "ac": "AC", "rate_km": 38, "base": 6499, "tag": "Corporate & Weddings"},
    ]
    return render(request, 'booking/cabs.html', {'vehicles': vehicles, 'today': timezone.localdate().isoformat()})


# ==================== BESTBUS OWNER PAYMENT STORE ADMIN ====================

def owner_admin_dashboard(request):
    owner_account = OwnerAccount.get_primary()
    if not (request.user.is_authenticated and request.user.is_staff):
        return render(request, 'booking/owner_admin.html', {
            'is_owner_authenticated': False,
            'owner_account': owner_account,
        })

    q = request.GET.get('q', '').strip()
    method_filter = request.GET.get('method', '').strip()
    status_filter = request.GET.get('status', '').strip()
    type_filter = request.GET.get('type', '').strip()

    txns_qs = PaymentTransaction.objects.select_related(
        'booking', 'booking__bus', 'booking__bus__source', 'booking__bus__destination', 'booking__bus__operator', 'owner_account'
    )
    if q:
        txns_qs = txns_qs.filter(
            Q(transaction_id__icontains=q)
            | Q(booking__pnr__icontains=q)
            | Q(customer_name__icontains=q)
            | Q(customer_email__icontains=q)
            | Q(customer_phone__icontains=q)
            | Q(payment_reference__icontains=q)
        )
    if method_filter:
        txns_qs = txns_qs.filter(payment_method__iexact=method_filter)
    if status_filter:
        txns_qs = txns_qs.filter(status__iexact=status_filter)
    if type_filter:
        txns_qs = txns_qs.filter(transaction_type__iexact=type_filter)

    transactions = list(txns_qs[:200])

    # Compute method breakdown for successful customer payments
    method_totals = {}
    for m in ['UPI', 'Card', 'NetBanking', 'Wallet']:
        agg = PaymentTransaction.objects.filter(transaction_type='CREDIT', status='SUCCESS', payment_method__iexact=m).aggregate(total=Sum('amount'))
        method_totals[m] = agg['total'] or 0

    total_credits_count = PaymentTransaction.objects.filter(transaction_type='CREDIT', status='SUCCESS').count()
    total_refunds_count = PaymentTransaction.objects.filter(transaction_type='REFUND').count()
    confirmed_bookings_count = Booking.objects.filter(status='CONFIRMED').count()
    recent_bookings = Booking.objects.select_related('bus', 'bus__operator', 'bus__source', 'bus__destination').prefetch_related('seats')[:20]

    return render(request, 'booking/owner_admin.html', {
        'is_owner_authenticated': True,
        'owner_account': owner_account,
        'transactions': transactions,
        'recent_bookings': recent_bookings,
        'method_totals': method_totals,
        'total_credits_count': total_credits_count,
        'total_refunds_count': total_refunds_count,
        'confirmed_bookings_count': confirmed_bookings_count,
        'q': q,
        'method_filter': method_filter,
        'status_filter': status_filter,
        'type_filter': type_filter,
    })


@require_POST
def owner_admin_login(request):
    username_or_email = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')
    user = authenticate(request, username=username_or_email, password=password)
    if not user and '@' in username_or_email:
        u_obj = User.objects.filter(email__iexact=username_or_email, is_staff=True).first()
        if u_obj:
            user = authenticate(request, username=u_obj.username, password=password)

    if user and user.is_staff:
        login(request, user)
        return redirect('owner_admin')

    return render(request, 'booking/owner_admin.html', {
        'is_owner_authenticated': False,
        'owner_account': OwnerAccount.get_primary(),
        'login_error': 'Invalid Owner Admin credentials. Use owner / bestbus123.',
    })


@require_POST
def owner_update_account(request):
    if not (request.user.is_authenticated and request.user.is_staff):
        return JsonResponse({'ok': False, 'error': 'Owner authentication required.'}, status=403)
    try:
        data = json.loads(request.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid payload'}, status=400)

    owner_account = OwnerAccount.get_primary()
    owner_account.owner_name = data.get('owner_name', owner_account.owner_name).strip() or owner_account.owner_name
    owner_account.business_name = data.get('business_name', owner_account.business_name).strip() or owner_account.business_name
    owner_account.upi_id = data.get('upi_id', owner_account.upi_id).strip() or owner_account.upi_id
    owner_account.bank_account_name = data.get('bank_account_name', owner_account.bank_account_name).strip() or owner_account.bank_account_name
    owner_account.bank_account_number = data.get('bank_account_number', owner_account.bank_account_number).strip() or owner_account.bank_account_number
    owner_account.ifsc_code = data.get('ifsc_code', owner_account.ifsc_code).strip().upper() or owner_account.ifsc_code
    owner_account.save()

    return JsonResponse({
        'ok': True,
        'message': 'BestBus Owner payout & settlement details updated!',
    })


@require_GET
def owner_export_payments_csv(request):
    if not (request.user.is_authenticated and request.user.is_staff):
        return redirect('owner_admin')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="bestbus_owner_payments.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Transaction ID', 'Date & Time', 'PNR', 'Route', 'Customer Name',
        'Customer Phone', 'Customer Email', 'Method', 'Reference',
        'Type', 'Amount (INR)', 'Status', 'Credited Owner Account', 'Notes',
    ])
    txns = PaymentTransaction.objects.select_related('booking', 'booking__bus__source', 'booking__bus__destination', 'owner_account').all()
    for t in txns:
        route = f"{t.booking.bus.source.name} -> {t.booking.bus.destination.name}"
        writer.writerow([
            t.transaction_id,
            t.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            t.booking.pnr,
            route,
            t.customer_name,
            t.customer_phone,
            t.customer_email,
            t.payment_method,
            t.payment_reference,
            t.transaction_type,
            t.amount,
            t.status,
            f"{t.owner_account.owner_name} ({t.owner_account.upi_id})",
            t.notes,
        ])
    return response


@require_GET
def api_owner_payments(request):
    if not (request.user.is_authenticated and request.user.is_staff):
        return JsonResponse({'ok': False, 'error': 'Owner authentication required.'}, status=403)
    owner_account = OwnerAccount.get_primary()
    txns = PaymentTransaction.objects.select_related('booking', 'booking__bus__source', 'booking__bus__destination')[:100]
    return JsonResponse({
        'ok': True,
        'owner': {
            'owner_name': owner_account.owner_name,
            'business_name': owner_account.business_name,
            'upi_id': owner_account.upi_id,
            'total_balance': owner_account.total_balance,
            'total_collected': owner_account.total_collected,
            'total_refunded': owner_account.total_refunded,
        },
        'payments': [
            {
                'transaction_id': t.transaction_id,
                'pnr': t.booking.pnr,
                'route': f"{t.booking.bus.source.name} -> {t.booking.bus.destination.name}",
                'customer_name': t.customer_name,
                'customer_phone': t.customer_phone,
                'customer_email': t.customer_email,
                'amount': t.amount,
                'payment_method': t.payment_method,
                'payment_reference': t.payment_reference,
                'transaction_type': t.transaction_type,
                'status': t.status,
                'settled_to_owner': t.settled_to_owner,
                'created_at': t.created_at.isoformat(),
            }
            for t in txns
        ],
    })
