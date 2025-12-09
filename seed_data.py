"""
Seed data script for Parky Spot IoT Smart Parking Dashboard.
Creates sample users, parking areas, and parking spots based on ESP32 sensor configuration.

Run with: python seed_data.py
"""

from app import app, db
from app.models import User, ParkingArea, ParkingSpot, SensorData
from datetime import datetime


def seed_database():
    """Seed the database with sample data."""
    
    with app.app_context():
        # Clear existing data (optional - comment out to preserve data)
        print("Clearing existing data...")
        SensorData.query.delete()
        ParkingSpot.query.delete()
        ParkingArea.query.delete()
        User.query.delete()
        db.session.commit()
        
        # ==================== CREATE USERS ====================
        print("Creating users...")
        
        # Admin user
        admin = User(
            username='admin',
            email='admin@parkyspot.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Regular user
        user = User(
            username='user',
            email='user@parkyspot.com',
            role='user'
        )
        user.set_password('user123')
        db.session.add(user)
        
        # Another test user
        test_user = User(
            username='john_doe',
            email='john@example.com',
            role='user'
        )
        test_user.set_password('password123')
        db.session.add(test_user)
        
        db.session.commit()
        print(f"Created {User.query.count()} users")
        
        # ==================== CREATE PARKING AREAS ====================
        print("Creating parking areas...")
        
        # Parking Area 1 - Main location (near Gwalior - as referenced in home.html)
        area1 = ParkingArea(
            name='Gole Ka Mandir Parking',
            latitude=26.2183,
            longitude=78.1828,
            hourly_rate=20.0,
            total_spots=4
        )
        db.session.add(area1)
        
        # Parking Area 2
        area2 = ParkingArea(
            name='Railway Station Parking',
            latitude=26.2124,
            longitude=78.1772,
            hourly_rate=30.0,
            total_spots=6
        )
        db.session.add(area2)
        
        # Parking Area 3
        area3 = ParkingArea(
            name='City Mall Parking',
            latitude=26.2220,
            longitude=78.1900,
            hourly_rate=25.0,
            total_spots=8
        )
        db.session.add(area3)
        
        db.session.commit()
        print(f"Created {ParkingArea.query.count()} parking areas")
        
        # ==================== CREATE PARKING SPOTS ====================
        # Based on ESP32 sensor configuration: sensors on pins 5, 19, 18, 23 (4 sensors)
        print("Creating parking spots (based on ESP32 sensor config)...")
        
        # Spots for Area 1 - corresponds to ESP32 sensors 1-4
        spots_area1 = [
            {'identifier': 'A1', 'sensor_id': '1', 'lat': 26.2183, 'lon': 78.1828},
            {'identifier': 'A2', 'sensor_id': '2', 'lat': 26.2184, 'lon': 78.1829},
            {'identifier': 'A3', 'sensor_id': '3', 'lat': 26.2185, 'lon': 78.1830},
            {'identifier': 'A4', 'sensor_id': '4', 'lat': 26.2186, 'lon': 78.1831},
        ]
        
        for spot_data in spots_area1:
            spot = ParkingSpot(
                spot_identifier=spot_data['identifier'],
                sensor_id=spot_data['sensor_id'],
                area_id=area1.id,
                latitude=spot_data['lat'],
                longitude=spot_data['lon'],
                is_occupied=False
            )
            db.session.add(spot)
        
        # Spots for Area 2
        spots_area2 = [
            {'identifier': 'B1', 'sensor_id': '5', 'lat': 26.2124, 'lon': 78.1772},
            {'identifier': 'B2', 'sensor_id': '6', 'lat': 26.2125, 'lon': 78.1773},
            {'identifier': 'B3', 'sensor_id': '7', 'lat': 26.2126, 'lon': 78.1774},
            {'identifier': 'B4', 'sensor_id': '8', 'lat': 26.2127, 'lon': 78.1775},
            {'identifier': 'B5', 'sensor_id': '9', 'lat': 26.2128, 'lon': 78.1776},
            {'identifier': 'B6', 'sensor_id': '10', 'lat': 26.2129, 'lon': 78.1777},
        ]
        
        for spot_data in spots_area2:
            spot = ParkingSpot(
                spot_identifier=spot_data['identifier'],
                sensor_id=spot_data['sensor_id'],
                area_id=area2.id,
                latitude=spot_data['lat'],
                longitude=spot_data['lon'],
                is_occupied=False
            )
            db.session.add(spot)
        
        # Spots for Area 3
        spots_area3 = [
            {'identifier': 'C1', 'sensor_id': '11', 'lat': 26.2220, 'lon': 78.1900},
            {'identifier': 'C2', 'sensor_id': '12', 'lat': 26.2221, 'lon': 78.1901},
            {'identifier': 'C3', 'sensor_id': '13', 'lat': 26.2222, 'lon': 78.1902},
            {'identifier': 'C4', 'sensor_id': '14', 'lat': 26.2223, 'lon': 78.1903},
            {'identifier': 'C5', 'sensor_id': '15', 'lat': 26.2224, 'lon': 78.1904},
            {'identifier': 'C6', 'sensor_id': '16', 'lat': 26.2225, 'lon': 78.1905},
            {'identifier': 'C7', 'sensor_id': '17', 'lat': 26.2226, 'lon': 78.1906},
            {'identifier': 'C8', 'sensor_id': '18', 'lat': 26.2227, 'lon': 78.1907},
        ]
        
        for spot_data in spots_area3:
            spot = ParkingSpot(
                spot_identifier=spot_data['identifier'],
                sensor_id=spot_data['sensor_id'],
                area_id=area3.id,
                latitude=spot_data['lat'],
                longitude=spot_data['lon'],
                is_occupied=False
            )
            db.session.add(spot)
        
        db.session.commit()
        print(f"Created {ParkingSpot.query.count()} parking spots")
        
        # ==================== CREATE SAMPLE SENSOR DATA ====================
        print("Creating sample sensor data...")
        
        # Simulate some sensor readings (mix of available and occupied)
        sensor_readings = [
            {'sensor_id': '1', 'status': 'Available'},
            {'sensor_id': '2', 'status': 'Occupied'},
            {'sensor_id': '3', 'status': 'Available'},
            {'sensor_id': '4', 'status': 'Available'},
            {'sensor_id': '5', 'status': 'Occupied'},
            {'sensor_id': '6', 'status': 'Available'},
        ]
        
        for reading in sensor_readings:
            sensor_data = SensorData(
                sensor_id=reading['sensor_id'],
                status=reading['status'],
                timestamp=datetime.utcnow()
            )
            db.session.add(sensor_data)
        
        db.session.commit()
        print(f"Created {SensorData.query.count()} sensor readings")
        
        # ==================== SUMMARY ====================
        print("\n" + "="*50)
        print("SEED DATA COMPLETE")
        print("="*50)
        print(f"\nUsers created:")
        for user in User.query.all():
            print(f"  - {user.username} ({user.role}) - password: {'admin123' if user.role == 'admin' else 'user123' if user.username == 'user' else 'password123'}")
        
        print(f"\nParking Areas created:")
        for area in ParkingArea.query.all():
            print(f"  - {area.name}: {area.total_spots} spots @ ₹{area.hourly_rate}/hr")
        
        print(f"\nParking Spots created: {ParkingSpot.query.count()}")
        print(f"Sensor readings created: {SensorData.query.count()}")
        print("\n" + "="*50)


if __name__ == '__main__':
    seed_database()
