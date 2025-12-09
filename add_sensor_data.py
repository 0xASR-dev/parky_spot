"""
Script to add more sensor data to simulate IoT system working.
Run with: python add_sensor_data.py
"""

from app import app, db
from app.models import SensorData, ParkingSpot
from datetime import datetime, timedelta
import random

def add_sensor_data():
    """Add more sensor data to simulate IoT sensors."""
    
    with app.app_context():
        print("Adding sensor data to simulate IoT system...")
        
        # Get all parking spots
        spots = ParkingSpot.query.all()
        
        if not spots:
            print("No parking spots found. Please run seed_data.py first.")
            return
        
        # Add sensor readings for each spot
        readings_added = 0
        
        for spot in spots:
            # Create multiple sensor readings over time to simulate real IoT data
            for i in range(10):
                # Random time in the past 24 hours
                time_offset = timedelta(
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                )
                timestamp = datetime.utcnow() - time_offset
                
                # Random status (70% available, 30% occupied for realistic data)
                status = 'Available' if random.random() > 0.3 else 'Occupied'
                
                sensor_data = SensorData(
                    sensor_id=spot.sensor_id,
                    status=status,
                    timestamp=timestamp
                )
                db.session.add(sensor_data)
                readings_added += 1
        
        # Add the latest readings to set current state
        print("\nSetting current sensor states...")
        
        # Define current states for each sensor (mix of available and occupied)
        current_states = [
            ('1', 'Available'),
            ('2', 'Occupied'),
            ('3', 'Available'),
            ('4', 'Occupied'),
            ('5', 'Available'),
            ('6', 'Available'),
            ('7', 'Occupied'),
            ('8', 'Available'),
            ('9', 'Available'),
            ('10', 'Occupied'),
            ('11', 'Available'),
            ('12', 'Available'),
            ('13', 'Occupied'),
            ('14', 'Available'),
            ('15', 'Occupied'),
            ('16', 'Available'),
            ('17', 'Available'),
            ('18', 'Occupied'),
        ]
        
        for sensor_id, status in current_states:
            # Check if spot exists with this sensor_id
            spot = ParkingSpot.query.filter_by(sensor_id=sensor_id).first()
            if spot:
                sensor_data = SensorData(
                    sensor_id=sensor_id,
                    status=status,
                    timestamp=datetime.utcnow()
                )
                db.session.add(sensor_data)
                
                # Update spot's is_occupied field
                spot.is_occupied = (status == 'Occupied')
                readings_added += 1
        
        db.session.commit()
        
        print(f"\n{'='*50}")
        print("SENSOR DATA ADDED SUCCESSFULLY")
        print(f"{'='*50}")
        print(f"\nTotal sensor readings added: {readings_added}")
        print(f"Total sensor readings in database: {SensorData.query.count()}")
        
        # Show current status summary
        print("\n--- Current Parking Status ---")
        print(f"Available spots: {ParkingSpot.query.filter_by(is_occupied=False).count()}")
        print(f"Occupied spots: {ParkingSpot.query.filter_by(is_occupied=True).count()}")
        
        # Show recent sensor readings
        print("\n--- Recent Sensor Readings ---")
        recent = SensorData.query.order_by(SensorData.timestamp.desc()).limit(10).all()
        for reading in recent:
            print(f"  Sensor {reading.sensor_id}: {reading.status} at {reading.timestamp.strftime('%H:%M:%S')}")
        
        print(f"\n{'='*50}")


if __name__ == '__main__':
    add_sensor_data()
