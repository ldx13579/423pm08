from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import User, Property, Booking, BookingStatus, PropertyStatus
from app.utils.notification import NotificationService

booking = Blueprint('booking', __name__)

@booking.route('/create', methods=['POST'])
@jwt_required()
def create_booking():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供预约信息'
        }), 400
    
    property_id = data.get('property_id')
    booking_date_str = data.get('booking_date')
    preferred_time = data.get('preferred_time')
    contact_name = data.get('contact_name')
    contact_phone = data.get('contact_phone')
    message = data.get('message')
    
    if not all([property_id, booking_date_str, preferred_time, contact_name, contact_phone]):
        return jsonify({
            'status': 'error',
            'message': '房源ID、预约日期、期望时间、联系人姓名和电话为必填项'
        }), 400
    
    prop = Property.query.get(property_id)
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.status != PropertyStatus.AVAILABLE:
        return jsonify({
            'status': 'error',
            'message': '该房源当前不可预约'
        }), 400
    
    if prop.owner_id == user_id:
        return jsonify({
            'status': 'error',
            'message': '不能预约自己发布的房源'
        }), 400
    
    try:
        booking_date = datetime.strptime(booking_date_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({
            'status': 'error',
            'message': '预约日期格式错误，请使用YYYY-MM-DD格式'
        }), 400
    
    if booking_date.date() < datetime.utcnow().date():
        return jsonify({
            'status': 'error',
            'message': '预约日期不能早于今天'
        }), 400
    
    new_booking = Booking(
        property_id=property_id,
        tenant_id=user_id,
        booking_date=booking_date,
        preferred_time=preferred_time,
        contact_name=contact_name,
        contact_phone=contact_phone,
        message=message,
        status=BookingStatus.PENDING
    )
    
    db.session.add(new_booking)
    db.session.commit()
    
    NotificationService.notify_booking_request(new_booking)
    
    return jsonify({
        'status': 'success',
        'message': '预约请求已提交，等待房东确认',
        'data': {
            'booking_id': new_booking.id,
            'booking': new_booking.to_dict()
        }
    }), 201

@booking.route('/<int:booking_id>', methods=['GET'])
@jwt_required()
def get_booking(booking_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    booking_obj = Booking.query.get(booking_id)
    
    if not booking_obj:
        return jsonify({
            'status': 'error',
            'message': '预约不存在'
        }), 404
    
    if booking_obj.tenant_id != user_id and booking_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此预约'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'booking': booking_obj.to_dict(include_related=True)
        }
    })

@booking.route('/my', methods=['GET'])
@jwt_required()
def my_bookings():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    if user.is_tenant():
        query = Booking.query.filter_by(tenant_id=user_id)
    elif user.is_landlord():
        query = Booking.query.join(Property).filter(Property.owner_id == user_id)
    else:
        query = Booking.query
    
    if status_filter:
        try:
            status = BookingStatus(status_filter)
            query = query.filter(Booking.status == status)
        except ValueError:
            pass
    
    pagination = query.order_by(Booking.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'bookings': [b.to_dict(include_related=True) for b in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    })

@booking.route('/<int:booking_id>/confirm', methods=['POST'])
@jwt_required()
def confirm_booking(booking_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    booking_obj = Booking.query.get(booking_id)
    
    if not booking_obj:
        return jsonify({
            'status': 'error',
            'message': '预约不存在'
        }), 404
    
    if booking_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此预约'
        }), 403
    
    if booking_obj.status != BookingStatus.PENDING:
        return jsonify({
            'status': 'error',
            'message': '只能确认待处理的预约'
        }), 400
    
    data = request.get_json() or {}
    confirmed_time_str = data.get('confirmed_time')
    landlord_message = data.get('landlord_message')
    
    confirmed_time = None
    if confirmed_time_str:
        try:
            confirmed_time = datetime.strptime(confirmed_time_str, '%Y-%m-%d %H:%M')
        except ValueError:
            pass
    
    booking_obj.confirm(confirmed_time)
    if landlord_message:
        booking_obj.landlord_message = landlord_message
    
    db.session.commit()
    
    NotificationService.notify_booking_confirmed(booking_obj)
    
    return jsonify({
        'status': 'success',
        'message': '预约已确认',
        'data': {
            'booking': booking_obj.to_dict()
        }
    })

@booking.route('/<int:booking_id>/reject', methods=['POST'])
@jwt_required()
def reject_booking(booking_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    booking_obj = Booking.query.get(booking_id)
    
    if not booking_obj:
        return jsonify({
            'status': 'error',
            'message': '预约不存在'
        }), 404
    
    if booking_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此预约'
        }), 403
    
    if booking_obj.status != BookingStatus.PENDING:
        return jsonify({
            'status': 'error',
            'message': '只能拒绝待处理的预约'
        }), 400
    
    data = request.get_json() or {}
    landlord_message = data.get('landlord_message')
    
    booking_obj.reject(landlord_message)
    db.session.commit()
    
    NotificationService.notify_booking_rejected(booking_obj)
    
    return jsonify({
        'status': 'success',
        'message': '预约已拒绝',
        'data': {
            'booking': booking_obj.to_dict()
        }
    })

@booking.route('/<int:booking_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_booking(booking_id):
    user_id = get_jwt_identity()
    
    booking_obj = Booking.query.get(booking_id)
    
    if not booking_obj:
        return jsonify({
            'status': 'error',
            'message': '预约不存在'
        }), 404
    
    if booking_obj.tenant_id != user_id:
        return jsonify({
            'status': 'error',
            'message': '无权限取消此预约'
        }), 403
    
    if booking_obj.status not in [BookingStatus.PENDING, BookingStatus.CONFIRMED]:
        return jsonify({
            'status': 'error',
            'message': '该预约状态不可取消'
        }), 400
    
    booking_obj.cancel()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '预约已取消',
        'data': {
            'booking': booking_obj.to_dict()
        }
    })

@booking.route('/<int:booking_id>/complete', methods=['POST'])
@jwt_required()
def complete_booking(booking_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    booking_obj = Booking.query.get(booking_id)
    
    if not booking_obj:
        return jsonify({
            'status': 'error',
            'message': '预约不存在'
        }), 404
    
    if booking_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此预约'
        }), 403
    
    if booking_obj.status != BookingStatus.CONFIRMED:
        return jsonify({
            'status': 'error',
            'message': '只能标记已确认的预约为已完成'
        }), 400
    
    booking_obj.complete()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '预约已标记为已完成',
        'data': {
            'booking': booking_obj.to_dict()
        }
    })
