from datetime import datetime
from enum import Enum
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db

class UserRole(str, Enum):
    LANDLORD = 'landlord'
    TENANT = 'tenant'
    ADMIN = 'admin'

class UserStatus(str, Enum):
    ACTIVE = 'active'
    INACTIVE = 'inactive'
    SUSPENDED = 'suspended'

class VerificationStatus(str, Enum):
    PENDING = 'pending'
    VERIFIED = 'verified'
    REJECTED = 'rejected'

class PropertyStatus(str, Enum):
    DRAFT = 'draft'
    AVAILABLE = 'available'
    RENTED = 'rented'
    UNAVAILABLE = 'unavailable'

class BookingStatus(str, Enum):
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'
    REJECTED = 'rejected'

class ApplicationStatus(str, Enum):
    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'
    WITHDRAWN = 'withdrawn'

class ContractStatus(str, Enum):
    DRAFT = 'draft'
    PENDING_SIGNATURE = 'pending_signature'
    SIGNED = 'signed'
    ACTIVE = 'active'
    EXPIRED = 'expired'
    TERMINATED = 'terminated'

class PaymentStatus(str, Enum):
    PENDING = 'pending'
    PAID = 'paid'
    OVERDUE = 'overdue'
    CANCELLED = 'cancelled'

class NotificationType(str, Enum):
    BOOKING_REQUEST = 'booking_request'
    BOOKING_CONFIRMED = 'booking_confirmed'
    BOOKING_REJECTED = 'booking_rejected'
    APPLICATION_SUBMITTED = 'application_submitted'
    APPLICATION_APPROVED = 'application_approved'
    APPLICATION_REJECTED = 'application_rejected'
    CONTRACT_SIGNATURE_REQUEST = 'contract_signature_request'
    CONTRACT_SIGNED = 'contract_signed'
    PAYMENT_DUE = 'payment_due'
    PAYMENT_OVERDUE = 'payment_overdue'
    PAYMENT_CONFIRMED = 'payment_confirmed'
    SYSTEM_ALERT = 'system_alert'

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    
    role = db.Column(db.Enum(UserRole), nullable=False, default=UserRole.TENANT)
    status = db.Column(db.Enum(UserStatus), nullable=False, default=UserStatus.ACTIVE)
    
    real_name = db.Column(db.String(50), nullable=True)
    id_number = db.Column(db.String(50), unique=True, nullable=True)
    id_verification_status = db.Column(db.Enum(VerificationStatus), default=VerificationStatus.PENDING)
    id_verification_date = db.Column(db.DateTime, nullable=True)
    
    avatar = db.Column(db.String(255), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    properties = db.relationship('Property', backref='owner', lazy='dynamic', foreign_keys='Property.owner_id')
    bookings_as_tenant = db.relationship('Booking', backref='tenant', lazy='dynamic', foreign_keys='Booking.tenant_id')
    applications_as_tenant = db.relationship('RentalApplication', backref='tenant', lazy='dynamic', foreign_keys='RentalApplication.tenant_id')
    contracts_as_tenant = db.relationship('Contract', backref='tenant', lazy='dynamic', foreign_keys='Contract.tenant_id')
    payments_as_tenant = db.relationship('Payment', backref='tenant', lazy='dynamic', foreign_keys='Payment.tenant_id')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', foreign_keys='Notification.user_id')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_landlord(self):
        return self.role == UserRole.LANDLORD
    
    def is_tenant(self):
        return self.role == UserRole.TENANT
    
    def is_admin(self):
        return self.role == UserRole.ADMIN
    
    def is_verified(self):
        return self.id_verification_status == VerificationStatus.VERIFIED
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'role': self.role.value,
            'status': self.status.value,
            'real_name': self.real_name,
            'id_verification_status': self.id_verification_status.value,
            'avatar': self.avatar,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

property_facility = db.Table(
    'property_facility',
    db.Column('property_id', db.Integer, db.ForeignKey('properties.id'), primary_key=True),
    db.Column('facility_id', db.Integer, db.ForeignKey('facilities.id'), primary_key=True)
)

class Facility(db.Model):
    __tablename__ = 'facilities'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    icon = db.Column(db.String(100), nullable=True)
    category = db.Column(db.String(50), nullable=True)
    description = db.Column(db.String(200), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'icon': self.icon,
            'category': self.category,
            'description': self.description
        }

class Property(db.Model):
    __tablename__ = 'properties'
    
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    province = db.Column(db.String(50), nullable=False)
    city = db.Column(db.String(50), nullable=False)
    district = db.Column(db.String(50), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    
    property_type = db.Column(db.String(50), nullable=False)
    bedrooms = db.Column(db.Integer, nullable=False, default=1)
    living_rooms = db.Column(db.Integer, nullable=False, default=0)
    bathrooms = db.Column(db.Integer, nullable=False, default=1)
    kitchens = db.Column(db.Integer, nullable=False, default=0)
    balconies = db.Column(db.Integer, nullable=False, default=0)
    
    area = db.Column(db.Float, nullable=False)
    floor = db.Column(db.Integer, nullable=True)
    total_floors = db.Column(db.Integer, nullable=True)
    orientation = db.Column(db.String(20), nullable=True)
    decoration = db.Column(db.String(50), nullable=True)
    
    expected_rent = db.Column(db.Integer, nullable=False)
    deposit_months = db.Column(db.Integer, nullable=False, default=1)
    min_lease_months = db.Column(db.Integer, nullable=False, default=1)
    payment_method = db.Column(db.String(50), nullable=False, default='monthly')
    
    status = db.Column(db.Enum(PropertyStatus), nullable=False, default=PropertyStatus.DRAFT)
    
    view_count = db.Column(db.Integer, default=0)
    favorite_count = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime, nullable=True)
    
    images = db.relationship('PropertyImage', backref='property', lazy='dynamic', cascade='all, delete-orphan')
    videos = db.relationship('PropertyVideo', backref='property', lazy='dynamic', cascade='all, delete-orphan')
    facilities = db.relationship('Facility', secondary=property_facility, backref='properties', lazy='dynamic')
    bookings = db.relationship('Booking', backref='property', lazy='dynamic', foreign_keys='Booking.property_id')
    applications = db.relationship('RentalApplication', backref='property', lazy='dynamic', foreign_keys='RentalApplication.property_id')
    contracts = db.relationship('Contract', backref='property', lazy='dynamic', foreign_keys='Contract.property_id')
    
    def is_available(self):
        return self.status == PropertyStatus.AVAILABLE
    
    def publish(self):
        self.status = PropertyStatus.AVAILABLE
        self.published_at = datetime.utcnow()
    
    def mark_as_rented(self):
        self.status = PropertyStatus.RENTED
    
    def increment_view_count(self):
        self.view_count += 1
    
    def get_location(self):
        return f"{self.province} {self.city} {self.district} {self.address}"
    
    def get_main_image(self):
        main_image = self.images.filter_by(is_main=True).first()
        if main_image:
            return main_image
        return self.images.first()
    
    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'owner_id': self.owner_id,
            'title': self.title,
            'description': self.description,
            'province': self.province,
            'city': self.city,
            'district': self.district,
            'address': self.address,
            'property_type': self.property_type,
            'bedrooms': self.bedrooms,
            'living_rooms': self.living_rooms,
            'bathrooms': self.bathrooms,
            'area': self.area,
            'floor': self.floor,
            'total_floors': self.total_floors,
            'orientation': self.orientation,
            'decoration': self.decoration,
            'expected_rent': self.expected_rent,
            'deposit_months': self.deposit_months,
            'min_lease_months': self.min_lease_months,
            'payment_method': self.payment_method,
            'status': self.status.value,
            'view_count': self.view_count,
            'favorite_count': self.favorite_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None
        }
        
        if include_details:
            main_image = self.get_main_image()
            data['main_image_url'] = main_image.url if main_image else None
            data['images'] = [img.to_dict() for img in self.images.all()]
            data['videos'] = [vid.to_dict() for vid in self.videos.all()]
            data['facilities'] = [f.to_dict() for f in self.facilities.all()]
            data['owner'] = self.owner.to_dict() if self.owner else None
        
        return data

class PropertyImage(db.Model):
    __tablename__ = 'property_images'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    is_main = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'property_id': self.property_id,
            'url': self.url,
            'is_main': self.is_main,
            'sort_order': self.sort_order
        }

class PropertyVideo(db.Model):
    __tablename__ = 'property_videos'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    filename = db.Column(db.String(255), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    thumbnail_url = db.Column(db.String(500), nullable=True)
    duration = db.Column(db.Integer, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'property_id': self.property_id,
            'url': self.url,
            'thumbnail_url': self.thumbnail_url,
            'duration': self.duration
        }

class Booking(db.Model):
    __tablename__ = 'bookings'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    booking_date = db.Column(db.DateTime, nullable=False)
    preferred_time = db.Column(db.String(100), nullable=False)
    contact_name = db.Column(db.String(50), nullable=False)
    contact_phone = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=True)
    
    status = db.Column(db.Enum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    landlord_message = db.Column(db.Text, nullable=True)
    confirmed_time = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def confirm(self, confirmed_time=None):
        self.status = BookingStatus.CONFIRMED
        if confirmed_time:
            self.confirmed_time = confirmed_time
    
    def reject(self, landlord_message=None):
        self.status = BookingStatus.REJECTED
        if landlord_message:
            self.landlord_message = landlord_message
    
    def cancel(self):
        self.status = BookingStatus.CANCELLED
    
    def complete(self):
        self.status = BookingStatus.COMPLETED
    
    def to_dict(self, include_related=False):
        data = {
            'id': self.id,
            'property_id': self.property_id,
            'tenant_id': self.tenant_id,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'preferred_time': self.preferred_time,
            'contact_name': self.contact_name,
            'contact_phone': self.contact_phone,
            'message': self.message,
            'status': self.status.value,
            'landlord_message': self.landlord_message,
            'confirmed_time': self.confirmed_time.isoformat() if self.confirmed_time else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_related:
            data['property'] = self.property.to_dict() if self.property else None
            data['tenant'] = self.tenant.to_dict() if self.tenant else None
        
        return data

class RentalApplication(db.Model):
    __tablename__ = 'rental_applications'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=True)
    
    expected_move_in_date = db.Column(db.DateTime, nullable=False)
    lease_months = db.Column(db.Integer, nullable=False)
    monthly_rent = db.Column(db.Integer, nullable=False)
    deposit_amount = db.Column(db.Integer, nullable=False)
    
    tenant_name = db.Column(db.String(50), nullable=False)
    tenant_phone = db.Column(db.String(20), nullable=False)
    tenant_id_number = db.Column(db.String(50), nullable=True)
    work_unit = db.Column(db.String(200), nullable=True)
    monthly_income = db.Column(db.Integer, nullable=True)
    emergency_contact = db.Column(db.String(50), nullable=True)
    emergency_phone = db.Column(db.String(20), nullable=True)
    
    additional_notes = db.Column(db.Text, nullable=True)
    
    status = db.Column(db.Enum(ApplicationStatus), nullable=False, default=ApplicationStatus.PENDING)
    landlord_feedback = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    contract = db.relationship('Contract', backref='application', uselist=False, foreign_keys='Contract.application_id')
    
    def approve(self, landlord_feedback=None):
        self.status = ApplicationStatus.APPROVED
        if landlord_feedback:
            self.landlord_feedback = landlord_feedback
        self.reviewed_at = datetime.utcnow()
    
    def reject(self, landlord_feedback=None):
        self.status = ApplicationStatus.REJECTED
        if landlord_feedback:
            self.landlord_feedback = landlord_feedback
        self.reviewed_at = datetime.utcnow()
    
    def withdraw(self):
        self.status = ApplicationStatus.WITHDRAWN
    
    def to_dict(self, include_related=False):
        data = {
            'id': self.id,
            'property_id': self.property_id,
            'tenant_id': self.tenant_id,
            'booking_id': self.booking_id,
            'expected_move_in_date': self.expected_move_in_date.isoformat() if self.expected_move_in_date else None,
            'lease_months': self.lease_months,
            'monthly_rent': self.monthly_rent,
            'deposit_amount': self.deposit_amount,
            'tenant_name': self.tenant_name,
            'tenant_phone': self.tenant_phone,
            'work_unit': self.work_unit,
            'monthly_income': self.monthly_income,
            'emergency_contact': self.emergency_contact,
            'emergency_phone': self.emergency_phone,
            'additional_notes': self.additional_notes,
            'status': self.status.value,
            'landlord_feedback': self.landlord_feedback,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_related:
            data['property'] = self.property.to_dict() if self.property else None
            data['tenant'] = self.tenant.to_dict() if self.tenant else None
            data['contract'] = self.contract.to_dict() if self.contract else None
        
        return data

class Contract(db.Model):
    __tablename__ = 'contracts'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    application_id = db.Column(db.Integer, db.ForeignKey('rental_applications.id'), nullable=True)
    
    contract_number = db.Column(db.String(50), unique=True, nullable=False)
    
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    
    monthly_rent = db.Column(db.Integer, nullable=False)
    deposit_amount = db.Column(db.Integer, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False, default='monthly')
    payment_day = db.Column(db.Integer, nullable=False, default=1)
    
    contract_content = db.Column(db.Text, nullable=True)
    contract_file = db.Column(db.String(255), nullable=True)
    
    tenant_signed = db.Column(db.Boolean, default=False)
    tenant_signed_at = db.Column(db.DateTime, nullable=True)
    tenant_signature = db.Column(db.String(500), nullable=True)
    
    landlord_signed = db.Column(db.Boolean, default=False)
    landlord_signed_at = db.Column(db.DateTime, nullable=True)
    landlord_signature = db.Column(db.String(500), nullable=True)
    
    status = db.Column(db.Enum(ContractStatus), nullable=False, default=ContractStatus.DRAFT)
    
    special_terms = db.Column(db.Text, nullable=True)
    termination_reason = db.Column(db.Text, nullable=True)
    terminated_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    payments = db.relationship('Payment', backref='contract', lazy='dynamic', foreign_keys='Payment.contract_id')
    
    def generate_contract_number(self):
        import uuid
        self.contract_number = f"RC-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    def is_fully_signed(self):
        return self.tenant_signed and self.landlord_signed
    
    def tenant_sign(self, signature_url=None):
        self.tenant_signed = True
        self.tenant_signed_at = datetime.utcnow()
        if signature_url:
            self.tenant_signature = signature_url
        if self.is_fully_signed():
            self.status = ContractStatus.SIGNED
    
    def landlord_sign(self, signature_url=None):
        self.landlord_signed = True
        self.landlord_signed_at = datetime.utcnow()
        if signature_url:
            self.landlord_signature = signature_url
        if self.is_fully_signed():
            self.status = ContractStatus.SIGNED
    
    def activate(self):
        if self.status == ContractStatus.SIGNED:
            self.status = ContractStatus.ACTIVE
    
    def terminate(self, reason):
        self.status = ContractStatus.TERMINATED
        self.termination_reason = reason
        self.terminated_at = datetime.utcnow()
    
    def is_active(self):
        return self.status == ContractStatus.ACTIVE
    
    def to_dict(self, include_related=False):
        data = {
            'id': self.id,
            'contract_number': self.contract_number,
            'property_id': self.property_id,
            'tenant_id': self.tenant_id,
            'landlord_id': self.landlord_id,
            'application_id': self.application_id,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'monthly_rent': self.monthly_rent,
            'deposit_amount': self.deposit_amount,
            'payment_method': self.payment_method,
            'payment_day': self.payment_day,
            'contract_file': self.contract_file,
            'tenant_signed': self.tenant_signed,
            'tenant_signed_at': self.tenant_signed_at.isoformat() if self.tenant_signed_at else None,
            'landlord_signed': self.landlord_signed,
            'landlord_signed_at': self.landlord_signed_at.isoformat() if self.landlord_signed_at else None,
            'status': self.status.value,
            'special_terms': self.special_terms,
            'termination_reason': self.termination_reason,
            'terminated_at': self.terminated_at.isoformat() if self.terminated_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_related:
            data['property'] = self.property.to_dict() if self.property else None
        
        return data

class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    payment_number = db.Column(db.String(50), unique=True, nullable=False)
    
    amount = db.Column(db.Integer, nullable=False)
    late_fee = db.Column(db.Integer, nullable=False, default=0)
    total_amount = db.Column(db.Integer, nullable=False)
    
    due_date = db.Column(db.DateTime, nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)
    
    payment_method = db.Column(db.String(50), nullable=True)
    transaction_id = db.Column(db.String(100), unique=True, nullable=True)
    
    status = db.Column(db.Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)
    
    payment_period = db.Column(db.String(50), nullable=False)
    is_deposit = db.Column(db.Boolean, default=False)
    
    late_notice_sent = db.Column(db.Boolean, default=False)
    late_notice_sent_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    receipt = db.relationship('Receipt', backref='payment', uselist=False, foreign_keys='Receipt.payment_id')
    
    def generate_payment_number(self):
        import uuid
        self.payment_number = f"PMT-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    def is_overdue(self):
        if self.status != PaymentStatus.PENDING:
            return False
        return datetime.utcnow() > self.due_date
    
    def mark_as_paid(self, payment_method, transaction_id=None):
        self.status = PaymentStatus.PAID
        self.paid_at = datetime.utcnow()
        self.payment_method = payment_method
        if transaction_id:
            self.transaction_id = transaction_id
    
    def calculate_late_fee(self, daily_rate, grace_days=0):
        if not self.is_overdue():
            return 0
        
        from datetime import timedelta
        overdue_days = (datetime.utcnow() - self.due_date).days
        actual_overdue_days = max(0, overdue_days - grace_days)
        
        if actual_overdue_days <= 0:
            return 0
        
        late_fee = int(self.amount * daily_rate * actual_overdue_days)
        self.late_fee = late_fee
        self.total_amount = self.amount + late_fee
        
        return late_fee
    
    def to_dict(self, include_related=False):
        data = {
            'id': self.id,
            'payment_number': self.payment_number,
            'contract_id': self.contract_id,
            'tenant_id': self.tenant_id,
            'amount': self.amount,
            'late_fee': self.late_fee,
            'total_amount': self.total_amount,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'payment_method': self.payment_method,
            'transaction_id': self.transaction_id,
            'status': self.status.value,
            'payment_period': self.payment_period,
            'is_deposit': self.is_deposit,
            'late_notice_sent': self.late_notice_sent,
            'late_notice_sent_at': self.late_notice_sent_at.isoformat() if self.late_notice_sent_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_related:
            data['receipt'] = self.receipt.to_dict() if self.receipt else None
        
        return data

class Receipt(db.Model):
    __tablename__ = 'receipts'
    
    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey('payments.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    receipt_number = db.Column(db.String(50), unique=True, nullable=False)
    
    amount = db.Column(db.Integer, nullable=False)
    payment_date = db.Column(db.DateTime, nullable=False)
    payment_method = db.Column(db.String(50), nullable=True)
    
    receipt_file = db.Column(db.String(255), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def generate_receipt_number(self):
        import uuid
        self.receipt_number = f"RCT-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    def to_dict(self):
        return {
            'id': self.id,
            'receipt_number': self.receipt_number,
            'payment_id': self.payment_id,
            'tenant_id': self.tenant_id,
            'amount': self.amount,
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'payment_method': self.payment_method,
            'receipt_file': self.receipt_file,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    notification_type = db.Column(db.Enum(NotificationType), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    
    related_id = db.Column(db.Integer, nullable=True)
    related_type = db.Column(db.String(50), nullable=True)
    
    is_read = db.Column(db.Boolean, default=False)
    read_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def mark_as_read(self):
        self.is_read = True
        self.read_at = datetime.utcnow()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'notification_type': self.notification_type.value,
            'title': self.title,
            'content': self.content,
            'related_id': self.related_id,
            'related_type': self.related_type,
            'is_read': self.is_read,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Favorite(db.Model):
    __tablename__ = 'favorites'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'property_id', name='unique_user_property_favorite'),
    )
