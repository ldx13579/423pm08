from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

api = Blueprint('api', __name__)

@api.route('/')
def index():
    return jsonify({
        'status': 'success',
        'message': '房屋租赁平台 API v1',
        'version': '1.0.0',
        'endpoints': {
            'auth': '/auth/*',
            'properties': '/property/*',
            'bookings': '/booking/*',
            'applications': '/application/*',
            'contracts': '/contract/*',
            'payments': '/payment/*'
        }
    })

@api.route('/dashboard/stats')
@jwt_required()
def dashboard_stats():
    user_id = get_jwt_identity()
    
    from app.models import User, Property, Booking, RentalApplication, Contract, Payment, BookingStatus, ApplicationStatus, ContractStatus, PaymentStatus
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    stats = {}
    
    if user.is_tenant():
        pending_bookings = Booking.query.filter_by(
            tenant_id=user_id,
            status=BookingStatus.PENDING
        ).count()
        
        pending_applications = RentalApplication.query.filter_by(
            tenant_id=user_id,
            status=ApplicationStatus.PENDING
        ).count()
        
        active_contracts = Contract.query.filter_by(
            tenant_id=user_id,
            status=ContractStatus.ACTIVE
        ).count()
        
        pending_payments = Payment.query.filter(
            Payment.tenant_id == user_id,
            Payment.status.in_([PaymentStatus.PENDING, PaymentStatus.OVERDUE])
        ).count()
        
        stats = {
            'pending_bookings': pending_bookings,
            'pending_applications': pending_applications,
            'active_contracts': active_contracts,
            'pending_payments': pending_payments
        }
    
    elif user.is_landlord():
        my_properties = Property.query.filter_by(owner_id=user_id).count()
        
        available_properties = Property.query.filter_by(
            owner_id=user_id,
            status='available'
        ).count()
        
        pending_bookings = Booking.query.join(Property).filter(
            Property.owner_id == user_id,
            Booking.status == BookingStatus.PENDING
        ).count()
        
        pending_applications = RentalApplication.query.join(Property).filter(
            Property.owner_id == user_id,
            RentalApplication.status == ApplicationStatus.PENDING
        ).count()
        
        active_contracts = Contract.query.filter_by(
            landlord_id=user_id,
            status=ContractStatus.ACTIVE
        ).count()
        
        stats = {
            'total_properties': my_properties,
            'available_properties': available_properties,
            'pending_bookings': pending_bookings,
            'pending_applications': pending_applications,
            'active_contracts': active_contracts
        }
    
    return jsonify({
        'status': 'success',
        'data': {
            'user_role': user.role.value,
            'stats': stats
        }
    })

@api.route('/search/quick')
def quick_search():
    from app.utils.search import PropertySearchEngine
    
    keyword = request.args.get('keyword', '')
    city = request.args.get('city')
    min_rent = request.args.get('min_rent', type=int)
    max_rent = request.args.get('max_rent', type=int)
    bedrooms = request.args.get('bedrooms')
    
    params = {}
    if keyword:
        params['keyword'] = keyword
    if city:
        params['city'] = city
    if min_rent is not None:
        params['min_rent'] = min_rent
    if max_rent is not None:
        params['max_rent'] = max_rent
    if bedrooms:
        params['bedrooms'] = bedrooms
    
    result = PropertySearchEngine.search_properties(params, page=1, per_page=10)
    
    return jsonify({
        'status': 'success',
        'data': result
    })

@api.route('/filters')
def get_filters():
    from app.utils.search import PropertySearchEngine
    
    options = PropertySearchEngine.get_filter_options()
    
    return jsonify({
        'status': 'success',
        'data': options
    })
