from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    college_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    reg_no = db.Column(db.String(50), nullable=False)
    id_card_image = db.Column(db.String(200), nullable=True)
    role = db.Column(db.String(10), nullable=False)  # 'rider' or 'pillion'
    area = db.Column(db.String(100), nullable=False)
    bike_name = db.Column(db.String(100), nullable=True)
    mileage = db.Column(db.Float, nullable=True)  # km per litre
    rating = db.Column(db.Float, default=5.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    rides = db.relationship('Ride', backref='rider', lazy=True, foreign_keys='Ride.rider_id')
    ride_requests = db.relationship('RideRequest', backref='pillion', lazy=True, foreign_keys='RideRequest.pillion_id')

    def __repr__(self):
        return f'<User {self.name} ({self.role})>'


class Ride(db.Model):
    __tablename__ = 'rides'

    id = db.Column(db.Integer, primary_key=True)
    rider_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    start_location = db.Column(db.String(200), nullable=False)
    destination = db.Column(db.String(200), nullable=False)
    distance = db.Column(db.Float, nullable=False)  # in km
    petrol_price = db.Column(db.Float, nullable=False)  # ₹ per litre
    calculated_amount = db.Column(db.Float, nullable=False)  # pillion share
    status = db.Column(db.String(20), default='available')  # available/completed/cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    requests = db.relationship('RideRequest', backref='ride', lazy=True)

    def __repr__(self):
        return f'<Ride {self.start_location} -> {self.destination}>'


class RideRequest(db.Model):
    __tablename__ = 'ride_requests'

    id = db.Column(db.Integer, primary_key=True)
    ride_id = db.Column(db.Integer, db.ForeignKey('rides.id'), nullable=False)
    pillion_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending/accepted/rejected/completed/cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<RideRequest ride={self.ride_id} pillion={self.pillion_id} status={self.status}>'


class Rating(db.Model):
    __tablename__ = 'ratings'

    id = db.Column(db.Integer, primary_key=True)
    ride_request_id = db.Column(db.Integer, db.ForeignKey('ride_requests.id'), nullable=False)
    rater_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rated_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    stars = db.Column(db.Integer, nullable=False)  # 1-5
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
