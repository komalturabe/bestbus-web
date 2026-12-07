import datetime
import random
from django.contrib.auth.models import User
from .models import City, BusOperator, BusSchedule, RoutePoint, Offer, OwnerAccount


CITIES_DATA = [
    ("Bangalore", "Karnataka", "BLR"),
    ("Hyderabad", "Telangana", "HYD"),
    ("Mumbai", "Maharashtra", "BOM"),
    ("Pune", "Maharashtra", "PNQ"),
    ("Chennai", "Tamil Nadu", "MAA"),
    ("Delhi", "Delhi", "DEL"),
    ("Jaipur", "Rajasthan", "JAI"),
    ("Goa", "Goa", "GOI"),
    ("Ahmedabad", "Gujarat", "AMD"),
    ("Vijayawada", "Andhra Pradesh", "VGA"),
    ("Coimbatore", "Tamil Nadu", "CJB"),
    ("Kochi", "Kerala", "COK"),
    ("Mysore", "Karnataka", "MYQ"),
    ("Chandigarh", "Chandigarh", "IXC"),
    ("Indore", "Madhya Pradesh", "IDR"),
    ("Kolkata", "West Bengal", "CCU"),
    ("Visakhapatnam", "Andhra Pradesh", "VTZ"),
    ("Surat", "Gujarat", "STV"),
    ("Nagpur", "Maharashtra", "NAG"),
    ("Lucknow", "Uttar Pradesh", "LKO"),
]

CITY_POINTS = {
    "Bangalore": [
        ("Majestic - Ananda Rao Circle", "Near Gandhi Statue, Platform 4"),
        ("Madiwala", "Opposite St. John's Hospital, Silk Board Road"),
        ("Silk Board Junction", "Near Central Silk Board Bus Stop"),
        ("Electronic City", "Phase 1 Toll Gate, Hosur Road"),
        ("Hebbal", "Near Esteem Mall Flyover"),
    ],
    "Hyderabad": [
        ("Gachibowli", "Near ORR Junction, Opposite Radisson"),
        ("Kukatpally", "KPHB Colony Main Road, Pillar 742"),
        ("Ameerpet", "Near Mythrivanam Bus Stop"),
        ("Lakdikapul", "Near Telephone Bhavan"),
        ("Shamshabad", "Outer Ring Road Exit 14"),
    ],
    "Mumbai": [
        ("Dadar East", "Near Chitra Cinema, Swami Narayan Temple"),
        ("Borivali East", "National Park Main Gate, WE Highway"),
        ("Andheri East", "Bisleri Compound, Western Express Highway"),
        ("Sion Circle", "Opposite Sion Hospital"),
        ("Vashi Plaza", "Sector 17, Mumbai-Pune Highway"),
    ],
    "Pune": [
        ("Wakad", "Near Ginger Hotel, Mumbai-Bangalore Highway"),
        ("Hinjewadi", "Phase 1 Xion Mall Bus Stop"),
        ("Shivajinagar", "Sangamwadi Parking No. 3"),
        ("Swargate", "Near Natraj Hotel, MSRTC Stand"),
        ("Baner", "Near Orchid Hotel Bypass"),
    ],
    "Chennai": [
        ("Koyambedu", "CMBT Omni Bus Terminus, Bay 12"),
        ("Guindy", "Near Kathipara Flyover"),
        ("Perungalathur", "Near Railway Station Bus Stop"),
        ("Kilambakkam", "KCBT Kalaignar Bus Terminus"),
        ("Porur", "Near DLF IT Park Toll"),
    ],
    "Delhi": [
        ("ISBT Kashmere Gate", "Platform 18, Main Bus Terminal"),
        ("Majnu Ka Tilla", "Near Monastery Market Gate 2"),
        ("Dhaula Kuan", "Metro Pillar 94, NH-48"),
        ("RK Ashram Marg", "Metro Gate 3, Panchkuian Road"),
        ("IFFCO Chowk (Gurgaon)", "NH-48 Express Bus Bay"),
    ],
    "Jaipur": [
        ("Sindhi Camp", "Main RSRTC Bus Stand, Gate 2"),
        ("Narayan Singh Circle", "Near Trimurti Circle Bus Stop"),
        ("200 Feet Bypass", "Ajmer Road Express Highway"),
        ("Durgapura", "Tonk Road Bus Stop"),
    ],
    "Goa": [
        ("Panjim", "KTC Kadamba Bus Stand, Bay 6"),
        ("Mapusa", "Near Gandhi Circle Taxi Stand"),
        ("Madgaon", "KTC Bus Terminal, Fatorda"),
        ("Porvorim", "Near Mall De Goa Highway"),
    ],
    "Ahmedabad": [
        ("Paldi", "Near Shastri Bridge, Gujarat Travels Hub"),
        ("C.T.M Express Highway", "Under CTM Overbridge"),
        ("Iskcon Cross Road", "SG Highway Bus Bay"),
        ("Geeta Mandir", "GSRTC Central Bus Stand"),
    ],
    "Vijayawada": [
        ("Benz Circle", "Near Trendset Mall, NH-16"),
        ("Pandit Nehru Bus Station", "PNBS Platform 8"),
        ("Ramavarappadu Ring", "Eluru Road Highway"),
        ("Varadhi", "Near Krishna River Bridge"),
    ],
    "Coimbatore": [
        ("Gandhipuram", "Omni Bus Stand, Platform 5"),
        ("Omni Bus Stand", "Sathy Road Main Entrance"),
        ("Neelambur", "L&T Bypass Toll Plaza"),
        ("Hopecollege", "Avinashi Road Bus Bay"),
    ],
    "Kochi": [
        ("Vyttila Mobility Hub", "Bay 14, NH Bypass"),
        ("Edappally", "Near Lulu Mall Junction"),
        ("Aluva", "Bypass Flyover Bus Stop"),
        ("Kaloor", "Near Deshabhimani Junction"),
    ],
    "Mysore": [
        ("Suburban Bus Stand", "KSRTC Main Terminal, Bay 3"),
        ("Columbia Asia Circle", "Ring Road Mysore-Bangalore Highway"),
        ("Infosys Campus Gate", "Hebbal Industrial Area"),
    ],
    "Chandigarh": [
        ("ISBT Sector 43", "Counter 11, Inter-State Bus Terminal"),
        ("Tribune Chowk", "Dakshin Marg Bus Bay"),
        ("Zirakpur", "Near Metro Mall, Ambala Highway"),
    ],
    "Indore": [
        ("Vijay Nagar", "Near Radisson Square"),
        ("Sarwate Bus Stand", "Main Gate Platform 2"),
        ("Teen Imli Square", "AB Road Highway Bay"),
    ],
    "Kolkata": [
        ("Esplanade", "Babughat Bus Terminus, Bay 4"),
        ("Karunamoyee", "Salt Lake Sector II Bus Stand"),
        ("Santragachi", "Kona Expressway Bus Stop"),
    ],
}

OPERATORS_DATA = [
    # Private operators
    ("VRL Travels", False, "", "", "", 4.5, 48200, "#D84E55", "India's largest fleet of Volvo & Sleeper coaches with on-time assurance."),
    ("IntrCity SmartBus", False, "", "", "", 4.7, 36900, "#1E40AF", "Smart lounge boarding, live captain tracking, and sanitized washroom buses."),
    ("Orange Tours & Travels", False, "", "", "", 4.4, 29400, "#EA580C", "Premium Multi-Axle Scania & Volvo sleeper coaches across South & West India."),
    ("Zingbus Plus", False, "", "", "", 4.6, 22100, "#7C3AED", "On-time guarantee, zero cancellation fee options, and verified crew."),
    ("SRS Travels", False, "", "", "", 4.1, 31500, "#0F766E", "Trusted intercity bus network covering 300+ destinations daily."),
    ("NueGo Electric", False, "", "", "", 4.8, 18400, "#059669", "100% electric, whisper-quiet luxury A/C coaches with zero tailpipe emissions."),
    ("KPN Travels", False, "", "", "", 4.2, 27300, "#B91C1C", "South India's iconic sleeper & seater bus service with wide network."),
    ("Jabbar Travels", False, "", "", "", 4.3, 19800, "#1D4ED8", "High-comfort overnight sleeper buses connecting tech hubs."),
    ("Neeta Tours & Travels", False, "", "", "", 4.2, 24600, "#C2410C", "Frequent Volvo & Express buses across Maharashtra, Goa, and Gujarat."),
    ("National Travels", False, "", "", "", 4.0, 14500, "#4338CA", "Affordable and reliable daily sleeper & semi-sleeper coaches."),
    # Government RTCs (BestBus RTC section)
    ("APSRTC", True, "APSRTC", "Andhra Pradesh State Road Transport", "1539 services including Garuda, Garuda Plus and more", 3.9, 64200, "#C81E1E", "Official booking partner of APSRTC"),
    ("TSRTC", True, "TSRTC", "Telangana State Road Transport", "1450 services including Garuda Plus, Rajdhani and more", 4.0, 52100, "#BE123C", "Official booking partner of TSRTC"),
    ("KSRTC (Karnataka)", True, "KSRTC", "Karnataka State Road Transport", "1820 services including Airavat Club Class, Ambari Dream Class", 4.3, 71800, "#991B1B", "Official booking partner of KSRTC"),
    ("MSRTC", True, "MSRTC", "Maharashtra State Road Transport", "2100 services including Shivneri, Shivshahi, Ashwamedh", 4.1, 58300, "#B45309", "Official booking partner of MSRTC"),
    ("RSRTC", True, "RSRTC", "Rajasthan State Road Transport", "1240 services including Volvo, Express and Deluxe", 3.8, 38900, "#9A3412", "Official booking partner of RSRTC"),
    ("UPSRTC", True, "UPSRTC", "Uttar Pradesh State Road Transport", "1680 services including Janrath, Volvo, Shatabdi", 3.8, 41200, "#B91C1C", "Official booking partner of UPSRTC"),
    ("GSRTC", True, "GSRTC", "Gujarat State Road Transport", "1390 services including Gurjarnagari, Sleeper, Volvo", 4.0, 44500, "#1D4ED8", "Official booking partner of GSRTC"),
    ("TNSTC", True, "TNSTC", "Tamil Nadu State Transport Corp", "1750 services including Ultra Deluxe, AC Sleeper", 3.9, 49100, "#047857", "Official booking partner of TNSTC"),
]

OFFERS_DATA = [
    ("FIRST", "Save up to Rs 250 on your first BestBus ticket", "BUS", "31 Dec", "PERCENT", 15, 250, 400, "linear-gradient(135deg, #14532D 0%, #16A34A 100%)", "BESTBUS"),
    ("BUS300", "Save up to Rs 300 on A/C & Sleeper buses", "BUS", "31 Dec", "FLAT", 300, 300, 900, "linear-gradient(135deg, #065F46 0%, #10B981 100%)", "BUS"),
    ("SUPERHIT", "Save up to Rs 300 on AP, TS & KA routes", "RTC", "31 Dec", "PERCENT", 20, 300, 600, "linear-gradient(135deg, #166534 0%, #22C55E 100%)", "RTC"),
    ("BB200", "Flat Rs 200 OFF on BestBus Primo Top-Rated Buses", "PRIMO", "31 Dec", "FLAT", 200, 200, 750, "linear-gradient(135deg, #0F3D2E 0%, #1E7E5B 100%)", "PRIMO"),
    ("WOMEN15", "Extra 15% OFF on tickets for Women travellers", "WOMEN", "31 Dec", "PERCENT", 15, 225, 350, "linear-gradient(135deg, #047857 0%, #34D399 100%)", "WOMEN"),
    ("RETURN10", "Save 10% up to Rs 180 on Return Trip bookings", "BUS", "31 Dec", "PERCENT", 10, 180, 500, "linear-gradient(135deg, #1E3A2F 0%, #15803D 100%)", "BUS"),
]


def build_seat_config(seat_category, base_fare, seed_key):
    """Build BestBus Lower & Upper deck seat matrices."""
    rng = random.Random(seed_key)
    decks = {}

    if seat_category == 'SLEEPER':
        # 2+1 Sleeper: 6 columns x 3 rows (row 0 = top double, row 1 = lower double, aisle, row 2 = single window)
        for deck_key, deck_label, fare_delta in [('lower', 'Lower Deck', 50), ('upper', 'Upper Deck', 0)]:
            seats = []
            prefix = 'L' if deck_key == 'lower' else 'U'
            num = 1
            for col in range(6):
                for row_idx, is_window in [(0, True), (1, False), (2, True)]:
                    code = f"{prefix}{num}"
                    fare = base_fare + fare_delta + (50 if row_idx == 2 else 0)
                    # deterministic pre-booked & ladies seats
                    roll = rng.random()
                    prebooked = roll < 0.28
                    ladies_only = (not prebooked) and (roll > 0.84)
                    seats.append({
                        'code': code,
                        'deck': 'Lower' if deck_key == 'lower' else 'Upper',
                        'row': row_idx,
                        'col': col,
                        'type': 'sleeper',
                        'fare': fare,
                        'is_window': is_window,
                        'is_single': row_idx == 2,
                        'prebooked': prebooked,
                        'ladies_only': ladies_only,
                    })
                    num += 1
            decks[deck_key] = {'label': deck_label, 'cols': 6, 'rows': 3, 'layout': '2+1', 'seats': seats}

    elif seat_category == 'SEATER_SLEEPER':
        # Lower Deck = 2+1 Seater (8 cols x 3 rows), Upper Deck = 2+1 Sleeper (6 cols x 3 rows)
        lower_seats = []
        num = 1
        for col in range(8):
            for row_idx, is_window in [(0, True), (1, False), (2, True)]:
                code = f"L{num}"
                fare = base_fare + (40 if is_window else 0)
                roll = rng.random()
                prebooked = roll < 0.25
                ladies_only = (not prebooked) and (roll > 0.84)
                lower_seats.append({
                    'code': code,
                    'deck': 'Lower',
                    'row': row_idx,
                    'col': col,
                    'type': 'seater',
                    'fare': fare,
                    'is_window': is_window,
                    'is_single': row_idx == 2,
                    'prebooked': prebooked,
                    'ladies_only': ladies_only,
                })
                num += 1
        decks['lower'] = {'label': 'Lower Deck (Seater)', 'cols': 8, 'rows': 3, 'layout': '2+1', 'seats': lower_seats}

        upper_seats = []
        num = 1
        for col in range(6):
            for row_idx, is_window in [(0, True), (1, False), (2, True)]:
                code = f"U{num}"
                fare = base_fare + 220 + (60 if row_idx == 2 else 0)
                roll = rng.random()
                prebooked = roll < 0.30
                ladies_only = (not prebooked) and (roll > 0.85)
                upper_seats.append({
                    'code': code,
                    'deck': 'Upper',
                    'row': row_idx,
                    'col': col,
                    'type': 'sleeper',
                    'fare': fare,
                    'is_window': is_window,
                    'is_single': row_idx == 2,
                    'prebooked': prebooked,
                    'ladies_only': ladies_only,
                })
                num += 1
        decks['upper'] = {'label': 'Upper Deck (Sleeper)', 'cols': 6, 'rows': 3, 'layout': '2+1', 'seats': upper_seats}

    else:
        # 2+2 Seater single deck (9 cols x 4 rows)
        seats = []
        num = 1
        for col in range(9):
            for row_idx in range(4):
                is_window = row_idx in (0, 3)
                code = f"S{num}"
                fare = base_fare + (30 if is_window else 0)
                roll = rng.random()
                prebooked = roll < 0.26
                ladies_only = (not prebooked) and (roll > 0.86)
                seats.append({
                    'code': code,
                    'deck': 'Lower',
                    'row': row_idx,
                    'col': col,
                    'type': 'seater',
                    'fare': fare,
                    'is_window': is_window,
                    'is_single': False,
                    'prebooked': prebooked,
                    'ladies_only': ladies_only,
                })
                num += 1
        decks['lower'] = {'label': 'Seater Deck', 'cols': 9, 'rows': 4, 'layout': '2+2', 'seats': seats}

    total_seats = sum(len(d['seats']) for d in decks.values())
    return {'decks': decks, 'total_seats': total_seats}


def add_minutes_str(t, minutes):
    dt = datetime.datetime.combine(datetime.date.today(), t) + datetime.timedelta(minutes=minutes)
    return dt.strftime('%H:%M')


def create_route_points(bus):
    src_points = CITY_POINTS.get(bus.source.name, [
        (f"{bus.source.name} Central Bus Stand", "Main Terminal Bay 2"),
        (f"{bus.source.name} Bypass Junction", "National Highway Boarding Point"),
        (f"{bus.source.name} City Circle", "Near Railway Station"),
    ])
    dst_points = CITY_POINTS.get(bus.destination.name, [
        (f"{bus.destination.name} Central Bus Stand", "Main Drop Bay"),
        (f"{bus.destination.name} Outer Ring Road", "Highway Drop Point"),
        (f"{bus.destination.name} City Center", "Near Metro / Station"),
    ])

    points = []
    for idx, (name, landmark) in enumerate(src_points[:4]):
        points.append(RoutePoint(
            bus=bus,
            point_type='BOARDING',
            name=name,
            landmark=landmark,
            time=add_minutes_str(bus.departure_time, idx * 15),
            order=idx,
        ))
    for idx, (name, landmark) in enumerate(dst_points[:4]):
        offset = -((min(len(dst_points), 4) - 1 - idx) * 15)
        points.append(RoutePoint(
            bus=bus,
            point_type='DROPPING',
            name=name,
            landmark=landmark,
            time=add_minutes_str(bus.arrival_time, offset),
            order=idx,
        ))
    RoutePoint.objects.bulk_create(points)


# Bus templates for generating rich varied schedules on any corridor
BUS_TEMPLATES = [
    ("IntrCity SmartBus", "Bharat Benz A/C Sleeper (2+1)", True, "SLEEPER", "2+1", 1.15, 4.7, 612, True, True, True, "Save ₹150 with Primo Deal", ["Live Tracking", "WiFi", "Water Bottle", "Blankets", "Charging Point", "Reading Light", "Emergency Contact"]),
    ("VRL Travels", "Volvo Multi-Axle B11R A/C Sleeper (2+1)", True, "SLEEPER", "2+1", 1.10, 4.5, 845, True, True, False, "BestDeal: Instant ₹100 Off", ["Live Tracking", "Water Bottle", "Blankets", "Charging Point", "Reading Light", "CCTV"]),
    ("NueGo Electric", "Electric Luxury A/C Seater (2+2)", True, "SEATER", "2+2", 0.78, 4.8, 490, True, True, True, "Zero Emission Eco Coach", ["Live Tracking", "WiFi", "Water Bottle", "Charging Point", "CCTV", "Emergency Contact"]),
    ("Orange Tours & Travels", "Scania Multi-Axle A/C Semi-Sleeper/Sleeper (2+1)", True, "SEATER_SLEEPER", "2+1", 0.95, 4.4, 530, False, True, False, "BestDeal: Save ₹80", ["Live Tracking", "Water Bottle", "Blankets", "Charging Point", "Pillow"]),
    ("Zingbus Plus", "Volvo 9600 A/C Sleeper (2+1)", True, "SLEEPER", "2+1", 1.18, 4.6, 378, True, True, True, "On-Time Guarantee", ["Live Tracking", "WiFi", "Water Bottle", "Blankets", "Charging Point", "Reading Light", "Snacks"]),
    ("SRS Travels", "Non A/C Sleeper (2+1)", False, "SLEEPER", "2+1", 0.68, 4.0, 295, False, True, False, "", ["Charging Point", "Reading Light", "Emergency Contact"]),
    ("Jabbar Travels", "Mercedes Benz A/C Seater/Sleeper (2+1)", True, "SEATER_SLEEPER", "2+1", 0.90, 4.3, 410, False, True, True, "", ["Live Tracking", "Water Bottle", "Blankets", "Charging Point"]),
    ("KPN Travels", "A/C Sleeper (2+1)", True, "SLEEPER", "2+1", 0.92, 4.2, 340, False, True, False, "", ["Water Bottle", "Blankets", "Charging Point", "Reading Light"]),
    ("Neeta Tours & Travels", "Volvo A/C Seater (2+2)", True, "SEATER", "2+2", 0.74, 4.1, 460, False, True, False, "BestDeal: ₹60 Off", ["Live Tracking", "Water Bottle", "Charging Point", "Reading Light"]),
]

RTC_BY_CITY = {
    "Bangalore": ("KSRTC (Karnataka)", "Airavat Club Class Multi-Axle A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Mysore": ("KSRTC (Karnataka)", "Ambari Dream Class A/C Sleeper (2+1)", True, "SLEEPER", "2+1"),
    "Hyderabad": ("TSRTC", "Garuda Plus Volvo A/C Multi-Axle (2+2)", True, "SEATER", "2+2"),
    "Vijayawada": ("APSRTC", "Garuda Plus A/C Sleeper (2+1)", True, "SLEEPER", "2+1"),
    "Visakhapatnam": ("APSRTC", "Amaravati Volvo A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Mumbai": ("MSRTC", "Shivneri Volvo A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Pune": ("MSRTC", "Shivshahi A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Jaipur": ("RSRTC", "Volvo Multi-Axle A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Delhi": ("UPSRTC", "Janrath A/C Seater (2+2)", True, "SEATER", "2+2"),
    "Ahmedabad": ("GSRTC", "Volvo Sleeper A/C (2+1)", True, "SLEEPER", "2+1"),
    "Chennai": ("TNSTC", "Ultra Deluxe Non-A/C Seater (2+2)", False, "SEATER", "2+2"),
    "Coimbatore": ("TNSTC", "A/C Sleeper Cum Seater (2+1)", True, "SEATER_SLEEPER", "2+1"),
}

POPULAR_CORRIDORS = [
    # (from, to, duration_mins, base_price)
    ("Bangalore", "Hyderabad", 555, 899),
    ("Bangalore", "Chennai", 390, 649),
    ("Bangalore", "Goa", 690, 1099),
    ("Bangalore", "Mysore", 185, 349),
    ("Bangalore", "Coimbatore", 405, 699),
    ("Bangalore", "Kochi", 615, 999),
    ("Mumbai", "Pune", 215, 420),
    ("Mumbai", "Goa", 675, 1050),
    ("Mumbai", "Ahmedabad", 585, 850),
    ("Delhi", "Jaipur", 315, 549),
    ("Delhi", "Chandigarh", 285, 499),
    ("Delhi", "Lucknow", 525, 849),
    ("Hyderabad", "Vijayawada", 310, 520),
    ("Hyderabad", "Visakhapatnam", 690, 1090),
    ("Chennai", "Coimbatore", 510, 799),
    ("Pune", "Goa", 585, 899),
    ("Ahmedabad", "Surat", 270, 449),
    ("Indore", "Mumbai", 630, 990),
]

DEPARTURE_SLOTS = [
    datetime.time(5, 30),
    datetime.time(7, 15),
    datetime.time(9, 45),
    datetime.time(13, 30),
    datetime.time(16, 15),
    datetime.time(19, 30),
    datetime.time(21, 0),
    datetime.time(21, 45),
    datetime.time(22, 30),
    datetime.time(23, 15),
]


def generate_schedules_for_pair(source_city, dest_city, duration_mins=450, base_price=799):
    """Create 8-10 realistic bus schedules for a city pair if none exist."""
    if BusSchedule.objects.filter(source=source_city, destination=dest_city).exists():
        return

    operators_map = {op.name: op for op in BusOperator.objects.all()}
    rng = random.Random(f"{source_city.name}->{dest_city.name}")

    # Pick 7-8 private templates + 1-2 RTC buses
    chosen_templates = list(BUS_TEMPLATES)
    rng.shuffle(chosen_templates)
    chosen_templates = chosen_templates[:8]

    slots = list(DEPARTURE_SLOTS)
    created_buses = []

    for idx, tpl in enumerate(chosen_templates):
        op_name, bus_name, is_ac, seat_cat, layout, price_mult, rating, rcount, primo, live, free_cancel, deal, amenities = tpl
        op = operators_map.get(op_name)
        if not op:
            continue
        dep = slots[idx % len(slots)]
        dur = max(140, duration_mins + rng.randint(-35, 45))
        dep_dt = datetime.datetime.combine(datetime.date.today(), dep)
        arr_dt = dep_dt + datetime.timedelta(minutes=dur)
        next_day = arr_dt.date() > dep_dt.date()
        fare = int(round((base_price * price_mult) / 10.0) * 10)
        orig_fare = fare + rng.choice([80, 100, 150]) if deal else 0

        seat_data = build_seat_config(seat_cat, fare, f"{source_city.code}-{dest_city.code}-{op_name}-{idx}")
        state_code = source_city.code[:2].upper()
        bus_num = f"{state_code}-{rng.randint(1, 59):02d}-{rng.choice(['AG', 'BK', 'CR', 'DL', 'MH', 'TN'])}-{rng.randint(1000, 9999)}"

        bus = BusSchedule.objects.create(
            operator=op,
            bus_name=bus_name,
            bus_number=bus_num,
            source=source_city,
            destination=dest_city,
            departure_time=dep,
            arrival_time=arr_dt.time(),
            duration_minutes=dur,
            next_day_arrival=next_day,
            is_ac=is_ac,
            seat_category=seat_cat,
            layout_type=layout,
            base_fare=fare,
            original_fare=orig_fare,
            rating=round(min(4.9, max(3.6, rating + rng.uniform(-0.15, 0.15))), 1),
            rating_count=rcount + rng.randint(-40, 120),
            is_primo=primo,
            live_tracking=live,
            free_cancellation=free_cancel,
            red_deal=deal,
            amenities=amenities,
            total_seats=seat_data['total_seats'],
            seat_config=seat_data,
        )
        create_route_points(bus)
        created_buses.append(bus)

    # Add an official RTC bus if applicable
    rtc_info = RTC_BY_CITY.get(source_city.name) or RTC_BY_CITY.get(dest_city.name)
    if rtc_info:
        op_name, bus_name, is_ac, seat_cat, layout = rtc_info
        op = operators_map.get(op_name)
        if op:
            dep = slots[8]
            dur = duration_mins + 20
            dep_dt = datetime.datetime.combine(datetime.date.today(), dep)
            arr_dt = dep_dt + datetime.timedelta(minutes=dur)
            next_day = arr_dt.date() > dep_dt.date()
            fare = int(round((base_price * 0.72) / 10.0) * 10)
            seat_data = build_seat_config(seat_cat, fare, f"RTC-{source_city.code}-{dest_city.code}")
            bus = BusSchedule.objects.create(
                operator=op,
                bus_name=bus_name,
                bus_number=f"{op.rtc_code}-{rng.randint(1000, 9999)}",
                source=source_city,
                destination=dest_city,
                departure_time=dep,
                arrival_time=arr_dt.time(),
                duration_minutes=dur,
                next_day_arrival=next_day,
                is_ac=is_ac,
                seat_category=seat_cat,
                layout_type=layout,
                base_fare=fare,
                original_fare=0,
                rating=op.rating,
                rating_count=rng.randint(420, 1450),
                is_primo=False,
                live_tracking=True,
                free_cancellation=True,
                red_deal="Official Govt RTC Partner",
                amenities=["Live Tracking", "Water Bottle", "Charging Point", "Emergency Contact"],
                total_seats=seat_data['total_seats'],
                seat_config=seat_data,
            )
            create_route_points(bus)


def seed_database():
    """Populate initial cities, operators, offers, and bidirectional popular corridors."""
    cities = {}
    for name, state, code in CITIES_DATA:
        city, _ = City.objects.get_or_create(name=name, defaults={'state': state, 'code': code, 'popular': True})
        cities[name] = city

    for name, is_rtc, rtc_code, rtc_full, services, rating, total_r, color, desc in OPERATORS_DATA:
        BusOperator.objects.get_or_create(
            name=name,
            defaults={
                'is_rtc': is_rtc,
                'rtc_code': rtc_code,
                'rtc_full_name': rtc_full,
                'services_label': services,
                'rating': rating,
                'total_ratings': total_r,
                'accent_color': color,
                'description': desc,
            },
        )

    for code, title, cat, valid, dtype, dval, maxd, mina, grad, badge in OFFERS_DATA:
        Offer.objects.update_or_create(
            code=code,
            defaults={
                'title': title,
                'category': cat,
                'valid_till': valid,
                'discount_type': dtype,
                'discount_value': dval,
                'max_discount': maxd,
                'min_amount': mina,
                'gradient': grad,
                'badge_text': badge,
            },
        )
    Offer.objects.filter(code='RB200').delete()

    # Ensure primary BestBus Owner Payment Account & Admin Superuser exist
    OwnerAccount.get_primary()
    if not User.objects.filter(username='owner').exists():
        User.objects.create_superuser(
            username='owner',
            email='owner@bestbus.in',
            password='bestbus123',
            first_name='BestBus Owner',
        )

    # Ensure all bus deal labels use BestBus branding
    for bus in BusSchedule.objects.filter(red_deal__icontains='Deal'):
        if 'BestDeal' not in bus.red_deal and 'Primo' not in bus.red_deal:
            bus.red_deal = 'BestDeal: Special Offer'
            bus.save(update_fields=['red_deal'])

    # Seed bidirectional popular routes
    for src_name, dst_name, dur, price in POPULAR_CORRIDORS:
        src = cities[src_name]
        dst = cities[dst_name]
        generate_schedules_for_pair(src, dst, dur, price)
        generate_schedules_for_pair(dst, src, dur, price)
