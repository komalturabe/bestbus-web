import datetime
import json
from django.test import Client, TestCase
from django.utils import timezone

from .models import Booking, BusSchedule, OwnerAccount, PaymentTransaction
from .seed import seed_database


class BestBusEndToEndTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_database()

    def setUp(self):
        self.client = Client()
        self.today = timezone.localdate().isoformat()
        self.tomorrow = (timezone.localdate() + datetime.timedelta(days=1)).isoformat()

    def test_pages_render_ok(self):
        for url in [
            '/',
            f'/search/?from=Bangalore&to=Hyderabad&date={self.today}',
            f'/search/?from=Kochi&to=Jaipur&date={self.today}',
            '/manage-booking/',
            '/owner-admin/',
            '/trains/',
            '/cabs/',
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed for {url}")
            if url == '/':
                self.assertContains(resp, 'BestBus')

    def test_full_booking_owner_payment_store_and_refund_flow(self):
        bus = BusSchedule.objects.filter(source__name='Bangalore', destination__name='Hyderabad').first()
        self.assertIsNotNone(bus)

        # 1. Fetch seat map
        seats_resp = self.client.get(f'/api/buses/{bus.id}/seats/?date={self.today}')
        self.assertEqual(seats_resp.status_code, 200)
        seat_data = seats_resp.json()
        available_seat = None
        for deck in seat_data['decks'].values():
            for s in deck['seats']:
                if not s['is_booked']:
                    available_seat = s
                    break
            if available_seat:
                break
        self.assertIsNotNone(available_seat)

        # 2. Create booking & verify payment stored in BestBus Owner Account
        payload = {
            'bus_id': bus.id,
            'travel_date': self.today,
            'boarding_point': seat_data['boarding_points'][0]['name'],
            'boarding_time': seat_data['boarding_points'][0]['time'],
            'dropping_point': seat_data['dropping_points'][-1]['name'],
            'dropping_time': seat_data['dropping_points'][-1]['time'],
            'passengers': [{'seat_code': available_seat['code'], 'name': 'Aarav Patel', 'age': 28, 'gender': 'Male'}],
            'email': 'aarav@example.com',
            'phone': '9876543210',
            'promo_code': 'FIRST',
            'free_cancellation_addon': True,
            'payment_method': 'UPI',
            'payment_reference': 'aarav@okhdfcbank',
        }
        book_resp = self.client.post('/api/bookings/create/', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(book_resp.status_code, 200)
        body = book_resp.json()
        pnr = body['pnr']
        txn_id = body['transaction_id']
        self.assertTrue(pnr.startswith('BB'))
        self.assertTrue(txn_id.startswith('BBPAY'))

        booking = Booking.objects.get(pnr=pnr)
        owner_acc = OwnerAccount.get_primary()
        self.assertEqual(owner_acc.total_balance, booking.total_amount)
        self.assertEqual(owner_acc.total_collected, booking.total_amount)

        txn = PaymentTransaction.objects.get(transaction_id=txn_id)
        self.assertEqual(txn.transaction_type, 'CREDIT')
        self.assertEqual(txn.status, 'SUCCESS')
        self.assertTrue(txn.settled_to_owner)
        self.assertEqual(txn.payment_reference, 'aarav@okhdfcbank')

        # 3. Unauthenticated owner payments API must return 403
        unauth_api = self.client.get('/api/owner/payments/')
        self.assertEqual(unauth_api.status_code, 403)

        # 4. Login as BestBus Owner & verify payment store dashboard + CSV export + API
        login_resp = self.client.post('/owner-admin/login/', {'username': 'owner', 'password': 'bestbus123'})
        self.assertEqual(login_resp.status_code, 302)

        dash_resp = self.client.get('/owner-admin/')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, txn_id)
        self.assertContains(dash_resp, 'Aarav Patel')

        api_resp = self.client.get('/api/owner/payments/')
        self.assertEqual(api_resp.status_code, 200)
        self.assertEqual(api_resp.json()['owner']['total_balance'], booking.total_amount)
        self.assertEqual(len(api_resp.json()['payments']), 1)

        csv_resp = self.client.get('/owner-admin/export-csv/')
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn(txn_id, csv_resp.content.decode('utf-8'))

        # 5. Update Owner Account details
        upd = self.client.post(
            '/owner-admin/update-account/',
            data=json.dumps({'owner_name': 'Komal Owner', 'upi_id': 'komal@bestbus'}),
            content_type='application/json',
        )
        self.assertEqual(upd.status_code, 200)
        owner_acc.refresh_from_db()
        self.assertEqual(owner_acc.owner_name, 'Komal Owner')
        self.assertEqual(owner_acc.upi_id, 'komal@bestbus')

        # 6. Cancel ticket and verify refund transaction & owner balance update
        cancel_resp = self.client.post(f'/api/bookings/{pnr}/cancel/')
        self.assertEqual(cancel_resp.status_code, 200)
        owner_acc.refresh_from_db()
        self.assertEqual(owner_acc.total_balance, 0)
        self.assertEqual(owner_acc.total_refunded, booking.total_amount)
        self.assertEqual(PaymentTransaction.objects.filter(booking=booking, transaction_type='REFUND').count(), 1)
