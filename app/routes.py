from flask import render_template, request, redirect, url_for, flash, session, jsonify
from sqlalchemy import func
from functools import wraps
from app import app, db, socketio
from app.models import SensorData, db, ParkingSpot, Booking, ParkingArea, User
from datetime import datetime
import os


# ==================== AUTHENTICATION DECORATORS ====================
def login_required(f):
    """Decorator to require login for a route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin role for a route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin():
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


# ==================== CONTEXT PROCESSOR ====================
@app.context_processor
def inject_user():
    """Inject current user into all templates."""
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    return dict(current_user=user)


# Alias for templates using url_for('index')
@app.route('/', endpoint='index')
def home():
    # Get all parking areas with their spots and sensor data
    parking_areas = ParkingArea.query.all()
    areas_data = []

    for area in parking_areas:
        spots_data = []
        available_count = 0
        
        for spot in area.parking_spots:
            # Get latest sensor data
            latest_sensor = SensorData.query.filter_by(
                sensor_id=spot.sensor_id
            ).order_by(SensorData.timestamp.desc()).first()
            
            is_available = latest_sensor.status == 'Available' if latest_sensor else True
            if is_available:
                available_count += 1
            
            spots_data.append({
                'id': spot.id,
                'spot_identifier': spot.spot_identifier,
                'is_available': is_available
            })

        areas_data.append({
            'id': area.id,
            'name': area.name,
            'latitude': area.latitude,
            'longitude': area.longitude,
            'hourly_rate': area.hourly_rate,
            'total_spots': len(spots_data),
            'available_spots': available_count,
            'spots': spots_data
        })

    return render_template('home.html', parking_areas=areas_data)

@app.route('/hardware')
def hardware():
    """How the ESP32 side of the project works."""
    # Shown once a photo of the real build is saved at this path
    photo = 'Images/hardware.jpg'
    has_photo = os.path.exists(os.path.join(app.static_folder, photo))
    return render_template('hardware.html', photo=photo if has_photo else None)


@app.route('/terms')
def terms():
    return render_template('terms.html')


@app.route('/privacy')
def privacy():
    return render_template('privacy.html')


@app.route('/api/parking-areas')
def get_parking_areas():
    lat = float(request.args.get('lat', 0))
    lon = float(request.args.get('lon', 0))
    
    # Get all parking areas
    parking_areas = ParkingArea.query.all()
    areas_data = []

    for area in parking_areas:
        # Calculate distance (simplified)
        distance = ((area.latitude - lat) ** 2 + (area.longitude - lon) ** 2) ** 0.5
        
        if distance <= 5:  # Within 5 units
            spots_data = []
            available_count = 0
            
            for spot in area.parking_spots:
                latest_sensor = SensorData.query.filter_by(
                    sensor_id=spot.sensor_id
                ).order_by(SensorData.timestamp.desc()).first()
                
                is_available = latest_sensor.status == 'Available' if latest_sensor else True
                if is_available:
                    available_count += 1
                
                spots_data.append({
                    'id': spot.id,
                    'spot_identifier': spot.spot_identifier,
                    'is_available': is_available
                })

            areas_data.append({
                'id': area.id,
                'name': area.name,
                'latitude': area.latitude,
                'longitude': area.longitude,
                'hourly_rate': area.hourly_rate,
                'total_spots': len(spots_data),
                'available_spots': available_count,
                'spots': spots_data,
                'distance': distance
            })

    return jsonify(areas_data)


@app.route('/api/search-parking-areas')
def search_parking_areas():
    """Search parking areas by name or location keyword."""
    query = request.args.get('q', '').strip().lower()
    
    # Get all parking areas
    parking_areas = ParkingArea.query.all()
    areas_data = []

    for area in parking_areas:
        # Search by name (case-insensitive)
        if query and query not in area.name.lower():
            continue
            
        spots_data = []
        available_count = 0
        
        for spot in area.parking_spots:
            latest_sensor = SensorData.query.filter_by(
                sensor_id=spot.sensor_id
            ).order_by(SensorData.timestamp.desc()).first()
            
            is_available = latest_sensor.status == 'Available' if latest_sensor else True
            if is_available:
                available_count += 1
            
            spots_data.append({
                'id': spot.id,
                'spot_identifier': spot.spot_identifier,
                'is_available': is_available
            })

        areas_data.append({
            'id': area.id,
            'name': area.name,
            'lat': area.latitude,
            'lon': area.longitude,
            'rate': area.hourly_rate,
            'total_spots': len(area.parking_spots) if area.parking_spots else area.total_spots,
            'occupied_spots': len(area.parking_spots) - available_count if area.parking_spots else 0,
            'available': available_count > 0,
            'available_count': available_count,
            'spots': spots_data
        })

    return jsonify(areas_data)


@app.route('/slotbooking/<int:area_id>')
def slot_booking(area_id):
    """Show slot booking page for a parking area - requires login."""
    # Check if user is logged in
    if 'user_id' not in session:
        flash('Please login to book a parking spot.', 'info')
        # Store the intended destination for after login
        session['next_url'] = f'/slotbooking/{area_id}'
        return redirect(url_for('login'))
    
    # Get parking area details
    area = ParkingArea.query.get_or_404(area_id)
    
    # Get occupied and reserved slots
    occupied_slots = []
    reserved_slots = []
    
    for spot in area.parking_spots:
        latest_sensor = SensorData.query.filter_by(
            sensor_id=spot.sensor_id
        ).order_by(SensorData.timestamp.desc()).first()
        
        if latest_sensor and latest_sensor.status == 'Occupied':
            # Extract slot number from spot identifier (e.g., "A1" -> 1)
            try:
                slot_num = int(''.join(filter(str.isdigit, spot.spot_identifier)))
                occupied_slots.append(slot_num)
            except ValueError:
                pass
        
        # Check for active bookings
        active_booking = Booking.query.filter_by(
            spot_id=spot.id,
            status='active'
        ).first()
        if active_booking:
            try:
                slot_num = int(''.join(filter(str.isdigit, spot.spot_identifier)))
                reserved_slots.append(slot_num)
            except ValueError:
                pass
    
    # Generate available time slots
    available_times = []
    booked_times = []
    for hour in range(8, 22):  # 8 AM to 10 PM
        time_str = f"{hour:02d}:00 - {hour+1:02d}:00"
        available_times.append(time_str)
    
    spot_data = {
        'id': area.id,
        'name': area.name,
        'rate_per_hour': area.hourly_rate,
        'total_spots': area.total_spots
    }
    
    return render_template('slotbooking.html',
                         spot=spot_data,
                         occupied_slots=occupied_slots,
                         reserved_slots=reserved_slots,
                         available_times=available_times,
                         booked_times=booked_times)










@app.route('/sensordata')
@login_required
def sensor():
    """Display sensor data from the database."""
    sensor_data = SensorData.query.order_by(SensorData.timestamp.desc()).limit(50).all()
    return render_template('sensor_data.html', sensor_data=sensor_data)

@app.route('/update-sensor-data', methods=['POST'])
def update_sensor_data():
    """Receive sensor data from ESP32 and broadcast it via WebSocket."""
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400

        # Process and store data
        sensor_status = []
        for sensor, status in data.items():
            # Validate sensor key format
            if not sensor.startswith('sensor'):
                continue
            try:
                sensor_id = str(int(sensor.replace("sensor", "")))
            except ValueError:
                continue
            
            status_text = "Available" if status else "Occupied"

            # Update existing parking spot status if sensor exists
            spot = ParkingSpot.query.filter_by(sensor_id=sensor_id).first()
            if spot:
                spot.update_status_from_sensor(status_text)

            # Save sensor reading to database
            new_data = SensorData(sensor_id=sensor_id, status=status_text)
            db.session.add(new_data)
            sensor_status.append({"sensor_id": sensor_id, "status": status_text})

        db.session.commit()

        # Emit real-time update to WebSocket clients (no Socket.IO on Vercel)
        if socketio:
            socketio.emit('sensor_update', sensor_status)

        return jsonify({"message": "Data updated successfully", "sensors": len(sensor_status)}), 200
    except Exception as e:
        db.session.rollback()
        print(f"Error in update_sensor_data: {str(e)}")
        return jsonify({"error": str(e)}), 500
    


@app.route('/add-parking-area', methods=['GET', 'POST'])
@admin_required
def add_parking_area():
    """Admin only: Add a new parking area."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        latitude = request.form.get('latitude', '')
        longitude = request.form.get('longitude', '')
        hourly_rate = request.form.get('hourly_rate', '')
        total_spots = request.form.get('total_spots', '')
        
        # Input validation
        if not name:
            flash('Parking area name is required.', 'error')
            return render_template('add_parking_area.html')
        
        # Check for duplicate name
        if ParkingArea.query.filter_by(name=name).first():
            flash(f'Parking area "{name}" already exists.', 'error')
            return render_template('add_parking_area.html')
        
        try:
            lat = float(latitude)
            lon = float(longitude)
            rate = float(hourly_rate)
            spots = int(total_spots)
            
            if rate <= 0:
                flash('Hourly rate must be positive.', 'error')
                return render_template('add_parking_area.html')
            
            if spots <= 0:
                flash('Total spots must be at least 1.', 'error')
                return render_template('add_parking_area.html')
                
        except ValueError:
            flash('Invalid numeric values provided.', 'error')
            return render_template('add_parking_area.html')
        
        try:
            new_area = ParkingArea(
                name=name,
                latitude=lat,
                longitude=lon,
                hourly_rate=rate,
                total_spots=spots
            )
            db.session.add(new_area)
            db.session.commit()
            flash(f'Parking area "{name}" added successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding parking area: {str(e)}', 'error')
            return render_template('add_parking_area.html')
    
    # GET request
    return render_template('add_parking_area.html')


@app.route('/admin/area/delete/<int:area_id>', methods=['POST'])
@admin_required
def delete_parking_area(area_id):
    """Delete a parking area and all its associated spots."""
    try:
        area = ParkingArea.query.get_or_404(area_id)
        area_name = area.name
        
        # Delete all parking spots in this area first
        spots_deleted = ParkingSpot.query.filter_by(area_id=area_id).delete()
        
        # Delete any bookings associated with spots in this area
        # (This is handled by the cascade or we do it manually)
        
        # Delete the area
        db.session.delete(area)
        db.session.commit()
        
        flash(f'Parking area "{area_name}" and {spots_deleted} spots deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting parking area: {str(e)}', 'error')
    
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/spot/delete/<int:spot_id>', methods=['POST'])
@admin_required
def delete_parking_spot(spot_id):
    """Delete a parking spot."""
    try:
        spot = ParkingSpot.query.get_or_404(spot_id)
        spot_identifier = spot.spot_identifier
        
        db.session.delete(spot)
        db.session.commit()
        
        flash(f'Parking spot "{spot_identifier}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting parking spot: {str(e)}', 'error')
    
    return redirect(url_for('admin_dashboard'))


@app.route('/add-parking-spot', methods=['GET', 'POST'])
@admin_required
def add_parking_spot():
    """Admin only: Add a new parking spot to an area."""
    parking_areas = ParkingArea.query.all()
    
    # Get list of already used sensor IDs
    used_sensors = [spot.sensor_id for spot in ParkingSpot.query.all()]
    
    if not parking_areas:
        flash('Please create a parking area first.', 'error')
        return redirect(url_for('add_parking_area'))
    
    if request.method == 'POST':
        spot_identifier = request.form.get('spot_identifier', '').strip().upper()
        sensor_id = request.form.get('sensor_id', '').strip()
        area_id = request.form.get('area_id', '')
        latitude = request.form.get('latitude', '')
        longitude = request.form.get('longitude', '')
        
        # Input validation
        if not spot_identifier:
            flash('Spot identifier is required.', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
        
        if not sensor_id:
            flash('Sensor ID is required.', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
        
        # Check for duplicate spot identifier
        if ParkingSpot.query.filter_by(spot_identifier=spot_identifier).first():
            flash(f'Spot identifier "{spot_identifier}" already exists.', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
        
        # Check for duplicate sensor ID
        if ParkingSpot.query.filter_by(sensor_id=sensor_id).first():
            flash(f'Sensor ID "{sensor_id}" is already assigned to another spot.', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
        
        try:
            area = int(area_id)
            lat = float(latitude) if latitude else None
            lon = float(longitude) if longitude else None
            
            # Verify area exists
            if not ParkingArea.query.get(area):
                flash('Selected parking area does not exist.', 'error')
                return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
                
        except ValueError:
            flash('Invalid numeric values provided.', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
        
        try:
            new_spot = ParkingSpot(
                spot_identifier=spot_identifier,
                sensor_id=sensor_id,
                area_id=area,
                latitude=lat,
                longitude=lon,
                is_occupied=False
            )
            db.session.add(new_spot)
            db.session.commit()
            
            flash(f'Parking spot "{spot_identifier}" added successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding parking spot: {str(e)}', 'error')
            return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)
    
    # GET request - show form
    return render_template('add_parking_spot.html', parking_areas=parking_areas, used_sensors=used_sensors)

@app.route('/api/parking-area/<int:area_id>')
def get_parking_area(area_id):
    try:
        area = ParkingArea.query.get_or_404(area_id)
        return jsonify({
            'id': area.id,
            'name': area.name,
            'latitude': area.latitude,
            'longitude': area.longitude,
            'total_spots': area.total_spots,
            'available_spots': area.available_spots_count()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/parking-spots/<int:area_id>')
def get_area_spots(area_id):
    try:
        spots = ParkingSpot.query.filter_by(area_id=area_id).all()
        return jsonify([{
            'id': spot.id,
            'identifier': spot.spot_identifier,
            'is_occupied': spot.is_occupied,
            'latitude': spot.latitude,
            'longitude': spot.longitude
        } for spot in spots])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== AUTHENTICATION ROUTES ====================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login."""
    # Redirect if already logged in
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')
        
        # Find user in database
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            # Login successful
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash(f'Welcome back, {user.username}!', 'success')
            
            # Check if there's a stored redirect URL (e.g., from booking attempt)
            next_url = session.pop('next_url', None)
            if next_url:
                return redirect(next_url)
            
            # Redirect admin to admin dashboard, users to user dashboard
            if user.is_admin():
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Handle user registration."""
    # Redirect if already logged in
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not all([username, email, password, confirm_password]):
            flash('Please fill all required fields.', 'error')
            return render_template('signup.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('signup.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('signup.html')
        
        # Check if username or email already exists
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'error')
            return render_template('signup.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('signup.html')
        
        # Create new user
        try:
            new_user = User(
                username=username,
                email=email,
                role='user'  # Default role
            )
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating account: {str(e)}', 'error')
    
    return render_template('signup.html')


@app.route('/logout')
def logout():
    """Handle user logout."""
    username = session.get('username', 'User')
    session.clear()
    flash(f'Goodbye, {username}! You have been logged out.', 'success')
    return redirect(url_for('index'))


# ==================== ADMIN DASHBOARD ====================
@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard for parking management."""
    # Get statistics
    total_users = User.query.count()
    total_areas = ParkingArea.query.count()
    total_spots = ParkingSpot.query.count()
    total_bookings = Booking.query.count()
    
    # Get all parking areas with spot counts
    parking_areas = ParkingArea.query.all()
    
    # Get all parking spots with their area info
    parking_spots = ParkingSpot.query.all()
    
    # Get recent sensor data
    recent_sensors = SensorData.query.order_by(SensorData.timestamp.desc()).limit(10).all()
    
    # Get all users
    users = User.query.all()
    
    return render_template('admin_dashboard.html',
                           total_users=total_users,
                           total_areas=total_areas,
                           total_spots=total_spots,
                           total_bookings=total_bookings,
                           parking_areas=parking_areas,
                           parking_spots=parking_spots,
                           recent_sensors=recent_sensors,
                           users=users)


@app.route('/admin/users')
@admin_required
def admin_users():
    """Admin page to manage users."""
    users = User.query.all()
    return render_template('admin_users.html', users=users)


@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    """Delete a user (admin only)."""
    if user_id == session.get('user_id'):
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('admin_users'))
    
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.username} has been deleted.', 'success')
    return redirect(url_for('admin_users'))


# ==================== USER DASHBOARD ====================
@app.route('/dashboard')
@login_required
def user_dashboard():
    """User dashboard to view bookings and profile."""
    user = User.query.get(session['user_id'])
    bookings = Booking.query.filter_by(user_id=user.id).order_by(Booking.created_at.desc()).all()
    return render_template('dashboard.html', user=user, bookings=bookings)


@app.route('/book-slot', methods=['POST'])
@login_required
def book_slot():
    """Process a slot booking."""
    try:
        area_id = request.form.get('area_id')
        selected_slot = request.form.get('selected_slot')
        selected_time = request.form.get('selected_time')
        
        if not all([area_id, selected_slot, selected_time]):
            flash('Please select a slot and time.', 'error')
            return redirect(url_for('slot_booking', area_id=area_id))
        
        # Get the parking area
        area = ParkingArea.query.get_or_404(int(area_id))
        
        # Find the parking spot by slot number
        spot = ParkingSpot.query.filter_by(area_id=area.id).offset(int(selected_slot) - 1).first()
        
        if not spot:
            # Fallback to first spot if slot number doesn't match
            spot = ParkingSpot.query.filter_by(area_id=area.id).first()
        
        if not spot:
            flash('No parking spots available in this area.', 'error')
            return redirect(url_for('slot_booking', area_id=area_id))
        
        # Parse time slot
        time_parts = selected_time.split(' - ')
        start_hour = int(time_parts[0].split(':')[0])
        
        # Create booking
        from datetime import timedelta
        import uuid
        import random
        import string
        
        start_time = datetime.now().replace(hour=start_hour, minute=0, second=0, microsecond=0)
        end_time = start_time + timedelta(hours=1)
        
        # Generate unique transaction ID and verification code
        transaction_id = f"PKS-{uuid.uuid4().hex[:8].upper()}"
        verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        booking = Booking(
            transaction_id=transaction_id,
            verification_code=verification_code,
            user_id=session['user_id'],
            spot_id=spot.id,
            start_time=start_time,
            end_time=end_time,
            status='active',
            amount=0.0  # Will be calculated
        )
        
        # Add to session first so we can access relationships
        db.session.add(booking)
        db.session.flush()  # Get the ID without committing
        
        # Now calculate amount and generate QR code
        booking.calculate_amount()
        booking.generate_qr_code()
        
        db.session.commit()
        
        flash(f'Booking confirmed! Your slot is {selected_slot} at {selected_time}.', 'success')
        return redirect(url_for('booking_confirmation', booking_id=booking.id))
        
    except Exception as e:
        db.session.rollback()
        import traceback
        print(f"Booking error: {str(e)}")
        print(traceback.format_exc())
        flash(f'Error processing booking: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/booking/<int:booking_id>')
@login_required
def booking_confirmation(booking_id):
    """Show booking confirmation page."""
    booking = Booking.query.get_or_404(booking_id)
    
    # Ensure user owns this booking
    if booking.user_id != session['user_id']:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('user_dashboard'))
    
    return render_template('confirmation.html', booking=booking)


# ==================== API ENDPOINTS ====================
@app.route('/api/users')
@admin_required
def api_get_users():
    """API endpoint to get all users (admin only)."""
    users = User.query.all()
    return jsonify([user.to_dict() for user in users])


@app.route('/api/stats')
@admin_required
def api_get_stats():
    """API endpoint to get dashboard statistics (admin only)."""
    return jsonify({
        'total_users': User.query.count(),
        'total_areas': ParkingArea.query.count(),
        'total_spots': ParkingSpot.query.count(),
        'total_bookings': Booking.query.count(),
        'occupied_spots': ParkingSpot.query.filter_by(is_occupied=True).count(),
        'available_spots': ParkingSpot.query.filter_by(is_occupied=False).count()
    })
