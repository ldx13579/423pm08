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

class LandlordVerificationStatus(str, Enum):
    PENDING = 'pending'
    VERIFIED = 'verified'
    REJECTED = 'rejected'

class ContractReminderType(str, Enum):
    EXPIRY_15_DAYS = 'expiry_15_days'
    EXPIRY_7_DAYS = 'expiry_7_days'
    EXPIRY_1_DAY = 'expiry_1_day'

class NotificationType(str, Enum):
    BOOKING_REQUEST = 'booking_request'
    BOOKING_CONFIRMED = 'booking_confirmed'
    BOOKING_REJECTED = 'booking_rejected'
    APPLICATION_SUBMITTED = 'application_submitted'
    APPLICATION_APPROVED = 'application_approved'
    APPLICATION_REJECTED = 'application_rejected'
    CONTRACT_SIGNATURE_REQUEST = 'contract_signature_request'
    CONTRACT_SIGNED = 'contract_signed'
    CONTRACT_EXPIRY_REMINDER = 'contract_expiry_reminder'
    PAYMENT_DUE = 'payment_due'
    PAYMENT_OVERDUE = 'payment_overdue'
    PAYMENT_CONFIRMED = 'payment_confirmed'
    LANDLORD_VERIFICATION_APPROVED = 'landlord_verification_approved'
    LANDLORD_VERIFICATION_REJECTED = 'landlord_verification_rejected'
    NEW_REVIEW_RECEIVED = 'new_review_received'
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
    id_number = db.Column(db.String(50), nullable=True)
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

class LandlordVerification(db.Model):
    __tablename__ = 'landlord_verifications'
    
    id = db.Column(db.Integer, primary_key=True)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    id_card_front_url = db.Column(db.String(500), nullable=False)
    id_card_back_url = db.Column(db.String(500), nullable=False)
    id_number = db.Column(db.String(50), nullable=False)
    real_name = db.Column(db.String(50), nullable=False)
    
    property_proof_urls = db.Column(db.Text, nullable=True)
    property_proof_type = db.Column(db.String(50), nullable=True)
    
    additional_notes = db.Column(db.Text, nullable=True)
    
    status = db.Column(db.Enum(LandlordVerificationStatus), nullable=False, default=LandlordVerificationStatus.PENDING)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    review_notes = db.Column(db.Text, nullable=True)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    landlord = db.relationship('User', foreign_keys=[landlord_id], backref='verifications')
    
    def get_property_proof_urls(self):
        if not self.property_proof_urls:
            return []
        try:
            import json
            return json.loads(self.property_proof_urls)
        except (json.JSONDecodeError, TypeError):
            return [url.strip() for url in self.property_proof_urls.split(',') if url.strip()]
    
    def set_property_proof_urls(self, urls):
        import json
        if isinstance(urls, list):
            self.property_proof_urls = json.dumps(urls)
        else:
            self.property_proof_urls = str(urls)
    
    def approve(self, reviewer_id, review_notes=None):
        self.status = LandlordVerificationStatus.VERIFIED
        self.reviewer_id = reviewer_id
        self.review_notes = review_notes
        self.reviewed_at = datetime.utcnow()
        
        if self.landlord:
            self.landlord.id_verification_status = VerificationStatus.VERIFIED
            self.landlord.id_number = self.id_number
            self.landlord.real_name = self.real_name
    
    def reject(self, reviewer_id, review_notes=None):
        self.status = LandlordVerificationStatus.REJECTED
        self.reviewer_id = reviewer_id
        self.review_notes = review_notes
        self.reviewed_at = datetime.utcnow()
    
    def is_pending(self):
        return self.status == LandlordVerificationStatus.PENDING
    
    def is_verified(self):
        return self.status == LandlordVerificationStatus.VERIFIED
    
    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'landlord_id': self.landlord_id,
            'id_number': self.id_number[:6] + '****' + self.id_number[-4:] if self.id_number else None,
            'real_name': self.real_name,
            'property_proof_type': self.property_proof_type,
            'status': self.status.value,
            'review_notes': self.review_notes,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_details:
            data['id_card_front_url'] = self.id_card_front_url
            data['id_card_back_url'] = self.id_card_back_url
            data['property_proof_urls'] = self.get_property_proof_urls()
            data['additional_notes'] = self.additional_notes
        
        return data

class ComparisonList(db.Model):
    __tablename__ = 'comparison_lists'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False, default='对比列表')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    items = db.relationship('ComparisonItem', backref='comparison_list', lazy='dynamic', cascade='all, delete-orphan')
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'name', name='unique_user_comparison_list'),
    )
    
    def add_property(self, property_id):
        existing = ComparisonItem.query.filter_by(
            comparison_list_id=self.id,
            property_id=property_id
        ).first()
        
        if existing:
            return False
        
        item = ComparisonItem(
            comparison_list_id=self.id,
            property_id=property_id
        )
        db.session.add(item)
        return True
    
    def remove_property(self, property_id):
        item = ComparisonItem.query.filter_by(
            comparison_list_id=self.id,
            property_id=property_id
        ).first()
        
        if item:
            db.session.delete(item)
            return True
        return False
    
    def get_properties(self):
        items = self.items.order_by(ComparisonItem.created_at.asc()).all()
        return [item.property for item in items if item.property]
    
    def to_dict(self, include_properties=False):
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'item_count': self.items.count(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_properties:
            properties = self.get_properties()
            data['properties'] = [p.to_dict(include_details=True) for p in properties]
        
        return data

class ComparisonItem(db.Model):
    __tablename__ = 'comparison_items'
    
    id = db.Column(db.Integer, primary_key=True)
    comparison_list_id = db.Column(db.Integer, db.ForeignKey('comparison_lists.id'), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    property = db.relationship('Property', backref='comparison_items')
    
    __table_args__ = (
        db.UniqueConstraint('comparison_list_id', 'property_id', name='unique_comparison_item'),
    )

class ContractReminder(db.Model):
    __tablename__ = 'contract_reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), nullable=False)
    
    reminder_type = db.Column(db.Enum(ContractReminderType), nullable=False)
    reminder_days_before = db.Column(db.Integer, nullable=False)
    
    is_sent = db.Column(db.Boolean, default=False)
    sent_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    contract = db.relationship('Contract', backref='reminders')
    
    __table_args__ = (
        db.UniqueConstraint('contract_id', 'reminder_type', name='unique_contract_reminder'),
    )
    
    def mark_as_sent(self):
        self.is_sent = True
        self.sent_at = datetime.utcnow()

class TenantReview(db.Model):
    __tablename__ = 'tenant_reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    
    payment_score = db.Column(db.Integer, nullable=False, default=5)
    cleanliness_score = db.Column(db.Integer, nullable=False, default=5)
    communication_score = db.Column(db.Integer, nullable=False, default=5)
    overall_score = db.Column(db.Float, nullable=False, default=5.0)
    
    comment = db.Column(db.Text, nullable=True)
    
    is_anonymous = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    tenant = db.relationship('User', foreign_keys=[tenant_id], backref='received_reviews')
    landlord = db.relationship('User', foreign_keys=[landlord_id], backref='given_reviews')
    contract = db.relationship('Contract', backref='tenant_review', uselist=False)
    property = db.relationship('Property', backref='tenant_reviews')
    
    __table_args__ = (
        db.UniqueConstraint('contract_id', 'landlord_id', name='unique_tenant_review'),
    )
    
    def calculate_overall_score(self):
        scores = [self.payment_score, self.cleanliness_score, self.communication_score]
        valid_scores = [s for s in scores if s is not None and 1 <= s <= 5]
        if valid_scores:
            self.overall_score = sum(valid_scores) / len(valid_scores)
        else:
            self.overall_score = 5.0
    
    def get_score_description(self):
        score_labels = {
            1: '很差',
            2: '较差',
            3: '一般',
            4: '较好',
            5: '很好'
        }
        
        return {
            'payment': score_labels.get(self.payment_score, '未知'),
            'cleanliness': score_labels.get(self.cleanliness_score, '未知'),
            'communication': score_labels.get(self.communication_score, '未知'),
            'overall': score_labels.get(int(round(self.overall_score)), '未知')
        }
    
    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'landlord_id': self.landlord_id,
            'contract_id': self.contract_id,
            'property_id': self.property_id,
            'payment_score': self.payment_score,
            'cleanliness_score': self.cleanliness_score,
            'communication_score': self.communication_score,
            'overall_score': round(self.overall_score, 1),
            'comment': self.comment,
            'is_anonymous': self.is_anonymous,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_details:
            data['score_descriptions'] = self.get_score_description()
            if self.property:
                data['property_title'] = self.property.title
        
        return data

class TenantCredit(db.Model):
    __tablename__ = 'tenant_credits'
    
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    
    total_reviews = db.Column(db.Integer, nullable=False, default=0)
    average_score = db.Column(db.Float, nullable=False, default=5.0)
    
    on_time_payment_count = db.Column(db.Integer, nullable=False, default=0)
    late_payment_count = db.Column(db.Integer, nullable=False, default=0)
    
    total_contracts = db.Column(db.Integer, nullable=False, default=0)
    completed_contracts = db.Column(db.Integer, nullable=False, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    tenant = db.relationship('User', backref='credit_profile', uselist=False)
    
    def add_review(self, review: TenantReview):
        self.total_reviews += 1
        
        if self.total_reviews == 1:
            self.average_score = review.overall_score
        else:
            total_score = self.average_score * (self.total_reviews - 1)
            self.average_score = (total_score + review.overall_score) / self.total_reviews
    
    def record_payment(self, is_on_time: bool):
        if is_on_time:
            self.on_time_payment_count += 1
        else:
            self.late_payment_count += 1
    
    def get_credit_level(self):
        if self.average_score >= 4.5:
            return 'excellent'
        elif self.average_score >= 3.5:
            return 'good'
        elif self.average_score >= 2.5:
            return 'fair'
        else:
            return 'poor'
    
    def get_credit_description(self):
        levels = {
            'excellent': '信用优秀',
            'good': '信用良好',
            'fair': '信用一般',
            'poor': '信用较差'
        }
        return levels.get(self.get_credit_level(), '信用一般')
    
    def get_payment_rate(self):
        total = self.on_time_payment_count + self.late_payment_count
        if total == 0:
            return 100.0
        return round((self.on_time_payment_count / total) * 100, 1)
    
    def to_dict(self):
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'total_reviews': self.total_reviews,
            'average_score': round(self.average_score, 1),
            'credit_level': self.get_credit_level(),
            'credit_description': self.get_credit_description(),
            'on_time_payment_count': self.on_time_payment_count,
            'late_payment_count': self.late_payment_count,
            'on_time_payment_rate': self.get_payment_rate(),
            'total_contracts': self.total_contracts,
            'completed_contracts': self.completed_contracts,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class IDCardAssociationStatus(enum.Enum):
    ACTIVE = 'active'
    INACTIVE = 'inactive'


class IDCardAssociation(db.Model):
    __tablename__ = 'id_card_associations'
    
    id = db.Column(db.Integer, primary_key=True)
    
    id_number = db.Column(db.String(50), nullable=False, index=True)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    
    real_name = db.Column(db.String(50), nullable=True)
    
    is_primary = db.Column(db.Boolean, default=False)
    
    status = db.Column(db.Enum(IDCardAssociationStatus), default=IDCardAssociationStatus.ACTIVE)
    
    verification_source = db.Column(db.String(50), nullable=True)
    verification_date = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref='id_card_associations', foreign_keys=[user_id])
    
    __table_args__ = (
        db.UniqueConstraint('id_number', 'user_id', name='uq_id_number_user'),
    )
    
    @staticmethod
    def link_id_card_to_user(id_number, user_id, real_name=None, is_primary=False, verification_source=None):
        existing = IDCardAssociation.query.filter_by(
            id_number=id_number,
            user_id=user_id
        ).first()
        
        if existing:
            if existing.status != IDCardAssociationStatus.ACTIVE:
                existing.status = IDCardAssociationStatus.ACTIVE
                existing.updated_at = datetime.utcnow()
            if is_primary and not existing.is_primary:
                IDCardAssociation.query.filter_by(
                    user_id=user_id
                ).update({'is_primary': False})
                existing.is_primary = True
            if real_name:
                existing.real_name = real_name
            db.session.commit()
            return existing
        
        if is_primary:
            IDCardAssociation.query.filter_by(
                user_id=user_id
            ).update({'is_primary': False})
        
        association = IDCardAssociation(
            id_number=id_number,
            user_id=user_id,
            real_name=real_name,
            is_primary=is_primary,
            status=IDCardAssociationStatus.ACTIVE,
            verification_source=verification_source,
            verification_date=datetime.utcnow()
        )
        db.session.add(association)
        db.session.commit()
        
        return association
    
    @staticmethod
    def get_users_by_id_number(id_number):
        associations = IDCardAssociation.query.filter_by(
            id_number=id_number,
            status=IDCardAssociationStatus.ACTIVE
        ).all()
        return [assoc.user for assoc in associations]
    
    @staticmethod
    def get_associations_by_id_number(id_number):
        return IDCardAssociation.query.filter_by(
            id_number=id_number,
            status=IDCardAssociationStatus.ACTIVE
        ).all()
    
    @staticmethod
    def get_primary_association(user_id):
        return IDCardAssociation.query.filter_by(
            user_id=user_id,
            is_primary=True,
            status=IDCardAssociationStatus.ACTIVE
        ).first()
    
    @staticmethod
    def get_all_associations(user_id):
        return IDCardAssociation.query.filter_by(
            user_id=user_id,
            status=IDCardAssociationStatus.ACTIVE
        ).order_by(
            IDCardAssociation.is_primary.desc(),
            IDCardAssociation.created_at.asc()
        ).all()
    
    def deactivate(self):
        self.status = IDCardAssociationStatus.INACTIVE
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'id_number': self.id_number,
            'user_id': self.user_id,
            'real_name': self.real_name,
            'is_primary': self.is_primary,
            'status': self.status.value,
            'verification_source': self.verification_source,
            'verification_date': self.verification_date.isoformat() if self.verification_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class AsyncTaskStatus(enum.Enum):
    PENDING = 'pending'
    RUNNING = 'running'
    SUCCESS = 'success'
    FAILED = 'failed'
    RETRYING = 'retrying'


class AsyncTaskType(enum.Enum):
    EMAIL = 'email'
    SMS = 'sms'
    NOTIFICATION = 'notification'
    CONTRACT_REMINDER = 'contract_reminder'
    DATA_SYNC = 'data_sync'


class AsyncTask(db.Model):
    __tablename__ = 'async_tasks'
    
    id = db.Column(db.String(64), primary_key=True)
    
    task_type = db.Column(db.Enum(AsyncTaskType), nullable=False, index=True)
    
    status = db.Column(db.Enum(AsyncTaskStatus), default=AsyncTaskStatus.PENDING, index=True)
    
    payload = db.Column(db.Text, nullable=False)
    
    result = db.Column(db.Text, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    
    retry_count = db.Column(db.Integer, default=0)
    max_retries = db.Column(db.Integer, default=3)
    
    scheduled_at = db.Column(db.DateTime, nullable=True, index=True)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    @staticmethod
    def create_task(task_type, payload, scheduled_at=None, user_id=None, max_retries=3):
        import uuid
        task_id = str(uuid.uuid4())
        
        task = AsyncTask(
            id=task_id,
            task_type=task_type,
            status=AsyncTaskStatus.PENDING,
            payload=payload,
            retry_count=0,
            max_retries=max_retries,
            scheduled_at=scheduled_at,
            user_id=user_id
        )
        db.session.add(task)
        db.session.commit()
        
        return task
    
    @staticmethod
    def get_pending_tasks(limit=100):
        now = datetime.utcnow()
        return AsyncTask.query.filter(
            AsyncTask.status == AsyncTaskStatus.PENDING,
            db.or_(
                AsyncTask.scheduled_at == None,
                AsyncTask.scheduled_at <= now
            )
        ).order_by(
            AsyncTask.created_at.asc()
        ).limit(limit).all()
    
    def start(self):
        self.status = AsyncTaskStatus.RUNNING
        self.started_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def complete(self, result=None):
        self.status = AsyncTaskStatus.SUCCESS
        self.completed_at = datetime.utcnow()
        self.result = result
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def fail(self, error_message, can_retry=True):
        self.retry_count += 1
        self.error_message = error_message
        
        if can_retry and self.retry_count < self.max_retries:
            self.status = AsyncTaskStatus.RETRYING
            from datetime import timedelta
            self.scheduled_at = datetime.utcnow() + timedelta(minutes=self.retry_count * 5)
        else:
            self.status = AsyncTaskStatus.FAILED
            self.completed_at = datetime.utcnow()
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'task_type': self.task_type.value,
            'status': self.status.value,
            'payload': self.payload,
            'result': self.result,
            'error_message': self.error_message,
            'retry_count': self.retry_count,
            'max_retries': self.max_retries,
            'scheduled_at': self.scheduled_at.isoformat() if self.scheduled_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'user_id': self.user_id
        }
