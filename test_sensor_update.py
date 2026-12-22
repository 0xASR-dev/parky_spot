"""Sensor updates must work with and without Socket.IO (Vercel has none).

Run with: python test_sensor_update.py
"""
import os

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'  # never touch the real database
os.environ['VERCEL'] = '1'

from app import app, db, routes
from app.models import ParkingArea, ParkingSpot, SensorData


class FakeSocket:
    sent = None

    def emit(self, event, data):
        self.sent = (event, data)


with app.app_context():
    area = ParkingArea(name='Test', latitude=0, longitude=0, hourly_rate=10, total_spots=1)
    db.session.add(area)
    db.session.flush()
    db.session.add(ParkingSpot(spot_identifier='T1', sensor_id='1', area_id=area.id))
    db.session.commit()

    client = app.test_client()

    assert routes.socketio is None
    response = client.post('/update-sensor-data', json={'sensor1': 0})
    assert response.status_code == 200, response.get_json()
    db.session.expire_all()
    assert ParkingSpot.query.one().is_occupied
    assert SensorData.query.count() == 1

    routes.socketio = FakeSocket()
    assert client.post('/update-sensor-data', json={'sensor1': 1}).status_code == 200
    assert routes.socketio.sent == ('sensor_update', [{'sensor_id': '1', 'status': 'Available'}])

print('OK')
