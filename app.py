import os
import uuid
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from config import Config
from models import db, User, Ride, RideRequest, Rating
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

# Init extensions
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─── Helpers ─────────────────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def save_file(file):
    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        return filename
    return None

def calculate_pillion_share(distance, mileage, petrol_price):
    """Calculate pillion's share of petrol cost."""
    if mileage <= 0:
        return 0
    petrol_needed = distance / mileage
    total_cost = petrol_needed * petrol_price
    pillion_share = total_cost * 0.5
    if pillion_share > 75:
        pillion_share = 75
    return round(pillion_share, 2)

def update_user_rating(user_id):
    """Recalculate and update a user's average rating."""
    ratings = Rating.query.filter_by(rated_id=user_id).all()
    if ratings:
        avg = sum(r.stars for r in ratings) / len(ratings)
        user = User.query.get(user_id)
        user.rating = round(avg, 1)
        db.session.commit()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        gender = request.form.get('gender', '').strip()
        college_name = request.form.get('college_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        reg_no = request.form.get('reg_no', '').strip()
        area = request.form.get('area', '').strip()
        role = request.form.get('role', '').strip()
        bike_name = request.form.get('bike_name', '').strip()
        mileage = request.form.get('mileage', '').strip()

        # Validation
        if not all([name, phone, gender, college_name, email, password, reg_no, area, role]):
            flash('Please fill in all required fields.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please login.', 'danger')
            return render_template('register.html')

        if role == 'rider' and (not bike_name or not mileage):
            flash('Riders must provide bike name and mileage.', 'danger')
            return render_template('register.html')

        # Handle file upload
        id_card_image = None
        if 'id_card_image' in request.files:
            file = request.files['id_card_image']
            id_card_image = save_file(file)

        # Create user
        user = User(
            name=name,
            phone=phone,
            gender=gender,
            college_name=college_name,
            email=email,
            password_hash=generate_password_hash(password),
            reg_no=reg_no,
            id_card_image=id_card_image,
            role=role,
            area=area,
            bike_name=bike_name if role == 'rider' else None,
            mileage=float(mileage) if role == 'rider' and mileage else None,
            rating=5.0
        )
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=bool(remember))
            flash(f'Welcome back, {user.name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ─── Dashboard ────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'rider':
        return redirect(url_for('rider_dashboard'))
    else:
        return redirect(url_for('pillion_dashboard'))


# ─── Rider Routes ─────────────────────────────────────────────────────────────

@app.route('/rider/dashboard')
@login_required
def rider_dashboard():
    if current_user.role != 'rider':
        abort(403)
    rides = Ride.query.filter_by(rider_id=current_user.id).order_by(Ride.created_at.desc()).all()
    return render_template('rider_dashboard.html', rides=rides)


@app.route('/rider/create_ride', methods=['GET', 'POST'])
@login_required
def create_ride():
    if current_user.role != 'rider':
        abort(403)

    if request.method == 'POST':
        start_location = request.form.get('start_location', '').strip()
        destination = request.form.get('destination', '').strip()
        distance = request.form.get('distance', '').strip()
        petrol_price = request.form.get('petrol_price', '').strip()

        if not all([start_location, destination, distance, petrol_price]):
            flash('Please fill all ride details.', 'danger')
            return render_template('create_ride.html',
                                   google_maps_api_key=app.config['GOOGLE_MAPS_API_KEY'])

        try:
            distance = float(distance)
            petrol_price = float(petrol_price)
        except ValueError:
            flash('Distance and petrol price must be numbers.', 'danger')
            return render_template('create_ride.html',
                                   google_maps_api_key=app.config['GOOGLE_MAPS_API_KEY'])

        pillion_share = calculate_pillion_share(distance, current_user.mileage, petrol_price)

        ride = Ride(
            rider_id=current_user.id,
            start_location=start_location,
            destination=destination,
            distance=distance,
            petrol_price=petrol_price,
            calculated_amount=pillion_share,
            status='available'
        )
        db.session.add(ride)
        db.session.commit()
        flash(f'Ride created! Pillion share: ₹{pillion_share}', 'success')
        return redirect(url_for('rider_dashboard'))

    return render_template('create_ride.html',
                           google_maps_api_key=app.config['GOOGLE_MAPS_API_KEY'])


@app.route('/rider/ride/<int:ride_id>/requests')
@login_required
def ride_requests(ride_id):
    if current_user.role != 'rider':
        abort(403)
    ride = Ride.query.get_or_404(ride_id)
    if ride.rider_id != current_user.id:
        abort(403)
    requests_list = RideRequest.query.filter_by(ride_id=ride_id).all()
    return render_template('ride_requests.html', ride=ride, requests=requests_list)


@app.route('/rider/request/<int:req_id>/<action>')
@login_required
def handle_request(req_id, action):
    if current_user.role != 'rider':
        abort(403)
    req = RideRequest.query.get_or_404(req_id)
    if req.ride.rider_id != current_user.id:
        abort(403)
    if action == 'accept' and req.status == 'pending':
        req.status = 'accepted'
        flash('Ride request accepted!', 'success')
    elif action == 'reject' and req.status == 'pending':
        req.status = 'rejected'
        flash('Ride request rejected.', 'info')
    elif action == 'complete' and req.status == 'accepted':
        req.status = 'completed'
        req.ride.status = 'completed'
        flash('Ride marked as completed!', 'success')
    db.session.commit()
    return redirect(url_for('ride_requests', ride_id=req.ride_id))


@app.route('/rider/ride/<int:ride_id>/cancel')
@login_required
def cancel_ride(ride_id):
    if current_user.role != 'rider':
        abort(403)
    ride = Ride.query.get_or_404(ride_id)
    if ride.rider_id != current_user.id:
        abort(403)
    ride.status = 'cancelled'
    db.session.commit()
    flash('Ride cancelled.', 'info')
    return redirect(url_for('rider_dashboard'))


# ─── Pillion Routes ───────────────────────────────────────────────────────────

@app.route('/pillion/dashboard')
@login_required
def pillion_dashboard():
    if current_user.role != 'pillion':
        abort(403)
    area_filter = request.args.get('area', '').strip()
    dest_filter = request.args.get('destination', '').strip()

    query = Ride.query.filter_by(status='available')
    if area_filter:
        query = query.filter(Ride.start_location.ilike(f'%{area_filter}%'))
    if dest_filter:
        query = query.filter(Ride.destination.ilike(f'%{dest_filter}%'))

    rides = query.order_by(Ride.created_at.desc()).all()
    my_requests = RideRequest.query.filter_by(pillion_id=current_user.id).order_by(RideRequest.created_at.desc()).all()
    return render_template('pillion_dashboard.html', rides=rides, my_requests=my_requests,
                           area_filter=area_filter, dest_filter=dest_filter)


@app.route('/pillion/request/<int:ride_id>')
@login_required
def send_request(ride_id):
    if current_user.role != 'pillion':
        abort(403)
    ride = Ride.query.get_or_404(ride_id)
    if ride.status != 'available':
        flash('This ride is no longer available.', 'danger')
        return redirect(url_for('pillion_dashboard'))

    existing = RideRequest.query.filter_by(ride_id=ride_id, pillion_id=current_user.id).first()
    if existing:
        flash('You already requested this ride.', 'warning')
        return redirect(url_for('pillion_dashboard'))

    req = RideRequest(ride_id=ride_id, pillion_id=current_user.id, status='pending')
    db.session.add(req)
    db.session.commit()
    flash('Ride request sent! Wait for rider confirmation.', 'success')
    return redirect(url_for('pillion_dashboard'))


@app.route('/pillion/request/<int:req_id>/cancel')
@login_required
def cancel_request(req_id):
    if current_user.role != 'pillion':
        abort(403)
    req = RideRequest.query.get_or_404(req_id)
    if req.pillion_id != current_user.id:
        abort(403)
    req.status = 'cancelled'
    db.session.commit()
    flash('Request cancelled.', 'info')
    return redirect(url_for('pillion_dashboard'))


# ─── Rating ───────────────────────────────────────────────────────────────────

@app.route('/rate/<int:req_id>', methods=['GET', 'POST'])
@login_required
def rate_user(req_id):
    req = RideRequest.query.get_or_404(req_id)
    if req.status != 'completed':
        flash('Can only rate after ride is completed.', 'danger')
        return redirect(url_for('dashboard'))

    # Determine who is being rated
    if current_user.id == req.pillion_id:
        rated_id = req.ride.rider_id
    elif current_user.id == req.ride.rider_id:
        rated_id = req.pillion_id
    else:
        abort(403)

    existing = Rating.query.filter_by(ride_request_id=req_id, rater_id=current_user.id).first()
    if existing:
        flash('You already rated this ride.', 'warning')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        stars = int(request.form.get('stars', 5))
        stars = max(1, min(5, stars))
        rating = Rating(ride_request_id=req_id, rater_id=current_user.id,
                        rated_id=rated_id, stars=stars)
        db.session.add(rating)
        db.session.commit()
        update_user_rating(rated_id)
        flash('Rating submitted!', 'success')
        return redirect(url_for('dashboard'))

    rated_user = User.query.get(rated_id)
    return render_template('rate.html', req=req, rated_user=rated_user)


# ─── API for cost calculation ─────────────────────────────────────────────────

@app.route('/api/calculate_cost', methods=['POST'])
@login_required
def api_calculate_cost():
    data = request.get_json()
    distance = float(data.get('distance', 0))
    petrol_price = float(data.get('petrol_price', 0))
    mileage = current_user.mileage or 1
    share = calculate_pillion_share(distance, mileage, petrol_price)
    return jsonify({'pillion_share': share})


# ─── Profile ──────────────────────────────────────────────────────────────────

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')


# ─── Error Handlers ───────────────────────────────────────────────────────────

@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', code=403, message='Access Forbidden'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', code=404, message='Page Not Found'), 404


# ─── DB Init ──────────────────────────────────────────────────────────────────

@app.cli.command('init-db')
def init_db():
    """Initialize the database."""
    db.create_all()
    print('Database initialized successfully!')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
