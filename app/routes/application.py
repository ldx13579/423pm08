from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import User, Property, RentalApplication, ApplicationStatus, Booking, PropertyStatus
from app.utils.notification import NotificationService
from app.utils.contract import ContractService

application = Blueprint('application', __name__)

@application.route('/create', methods=['POST'])
@jwt_required()
def create_application():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供申请信息'
        }), 400
    
    property_id = data.get('property_id')
    booking_id = data.get('booking_id')
    expected_move_in_date_str = data.get('expected_move_in_date')
    lease_months = data.get('lease_months')
    monthly_rent = data.get('monthly_rent')
    deposit_amount = data.get('deposit_amount')
    
    tenant_name = data.get('tenant_name', user.real_name)
    tenant_phone = data.get('tenant_phone', user.phone)
    tenant_id_number = data.get('tenant_id_number', user.id_number)
    work_unit = data.get('work_unit')
    monthly_income = data.get('monthly_income')
    emergency_contact = data.get('emergency_contact')
    emergency_phone = data.get('emergency_phone')
    additional_notes = data.get('additional_notes')
    
    if not all([property_id, expected_move_in_date_str, lease_months, monthly_rent]):
        return jsonify({
            'status': 'error',
            'message': '房源ID、期望入住日期、租期和月租金为必填项'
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
            'message': '该房源当前不可申请'
        }), 400
    
    if prop.owner_id == user_id:
        return jsonify({
            'status': 'error',
            'message': '不能申请自己发布的房源'
        }), 400
    
    try:
        expected_move_in_date = datetime.strptime(expected_move_in_date_str, '%Y-%m-%d')
    except ValueError:
        return jsonify({
            'status': 'error',
            'message': '期望入住日期格式错误，请使用YYYY-MM-DD格式'
        }), 400
    
    if expected_move_in_date.date() < datetime.utcnow().date():
        return jsonify({
            'status': 'error',
            'message': '期望入住日期不能早于今天'
        }), 400
    
    try:
        lease_months = int(lease_months)
        if lease_months < 1:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({
            'status': 'error',
            'message': '租期必须为正整数'
        }), 400
    
    if lease_months < prop.min_lease_months:
        return jsonify({
            'status': 'error',
            'message': f'租期不能少于{prop.min_lease_months}个月'
        }), 400
    
    existing_applications = RentalApplication.query.filter(
        RentalApplication.property_id == property_id,
        RentalApplication.tenant_id == user_id,
        RentalApplication.status.in_([ApplicationStatus.PENDING, ApplicationStatus.APPROVED])
    ).first()
    
    if existing_applications:
        return jsonify({
            'status': 'error',
            'message': '您对该房源已有待处理或已通过的申请'
        }), 400
    
    actual_deposit = deposit_amount if deposit_amount is not None else (monthly_rent * prop.deposit_months)
    
    new_application = RentalApplication(
        property_id=property_id,
        tenant_id=user_id,
        booking_id=booking_id,
        expected_move_in_date=expected_move_in_date,
        lease_months=lease_months,
        monthly_rent=monthly_rent,
        deposit_amount=actual_deposit,
        tenant_name=tenant_name,
        tenant_phone=tenant_phone,
        tenant_id_number=tenant_id_number,
        work_unit=work_unit,
        monthly_income=monthly_income,
        emergency_contact=emergency_contact,
        emergency_phone=emergency_phone,
        additional_notes=additional_notes,
        status=ApplicationStatus.PENDING
    )
    
    db.session.add(new_application)
    db.session.commit()
    
    NotificationService.notify_application_submitted(new_application)
    
    return jsonify({
        'status': 'success',
        'message': '租房申请已提交，等待房东审核',
        'data': {
            'application_id': new_application.id,
            'application': new_application.to_dict()
        }
    }), 201

@application.route('/<int:application_id>', methods=['GET'])
@jwt_required()
def get_application(application_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    app_obj = RentalApplication.query.get(application_id)
    
    if not app_obj:
        return jsonify({
            'status': 'error',
            'message': '申请不存在'
        }), 404
    
    if app_obj.tenant_id != user_id and app_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此申请'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'application': app_obj.to_dict(include_related=True)
        }
    })

@application.route('/my', methods=['GET'])
@jwt_required()
def my_applications():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    if user.is_tenant():
        query = RentalApplication.query.filter_by(tenant_id=user_id)
    elif user.is_landlord():
        query = RentalApplication.query.join(Property).filter(Property.owner_id == user_id)
    else:
        query = RentalApplication.query
    
    if status_filter:
        try:
            status = ApplicationStatus(status_filter)
            query = query.filter(RentalApplication.status == status)
        except ValueError:
            pass
    
    pagination = query.order_by(RentalApplication.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'applications': [a.to_dict(include_related=True) for a in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    })

@application.route('/<int:application_id>/approve', methods=['POST'])
@jwt_required()
def approve_application(application_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    app_obj = RentalApplication.query.get(application_id)
    
    if not app_obj:
        return jsonify({
            'status': 'error',
            'message': '申请不存在'
        }), 404
    
    if app_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此申请'
        }), 403
    
    if app_obj.status != ApplicationStatus.PENDING:
        return jsonify({
            'status': 'error',
            'message': '只能审核待处理的申请'
        }), 400
    
    data = request.get_json() or {}
    landlord_feedback = data.get('landlord_feedback')
    
    app_obj.approve(landlord_feedback)
    db.session.commit()
    
    NotificationService.notify_application_approved(app_obj)
    
    try:
        contract = ContractService.create_contract_from_application(app_obj)
    except Exception as e:
        print(f"创建合同时出错: {e}")
    
    return jsonify({
        'status': 'success',
        'message': '申请已通过，合同已生成',
        'data': {
            'application': app_obj.to_dict()
        }
    })

@application.route('/<int:application_id>/reject', methods=['POST'])
@jwt_required()
def reject_application(application_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    app_obj = RentalApplication.query.get(application_id)
    
    if not app_obj:
        return jsonify({
            'status': 'error',
            'message': '申请不存在'
        }), 404
    
    if app_obj.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此申请'
        }), 403
    
    if app_obj.status != ApplicationStatus.PENDING:
        return jsonify({
            'status': 'error',
            'message': '只能审核待处理的申请'
        }), 400
    
    data = request.get_json() or {}
    landlord_feedback = data.get('landlord_feedback')
    
    app_obj.reject(landlord_feedback)
    db.session.commit()
    
    NotificationService.notify_application_rejected(app_obj)
    
    return jsonify({
        'status': 'success',
        'message': '申请已拒绝',
        'data': {
            'application': app_obj.to_dict()
        }
    })

@application.route('/<int:application_id>/withdraw', methods=['POST'])
@jwt_required()
def withdraw_application(application_id):
    user_id = get_jwt_identity()
    
    app_obj = RentalApplication.query.get(application_id)
    
    if not app_obj:
        return jsonify({
            'status': 'error',
            'message': '申请不存在'
        }), 404
    
    if app_obj.tenant_id != user_id:
        return jsonify({
            'status': 'error',
            'message': '无权限操作此申请'
        }), 403
    
    if app_obj.status != ApplicationStatus.PENDING:
        return jsonify({
            'status': 'error',
            'message': '只能撤回待处理的申请'
        }), 400
    
    app_obj.withdraw()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '申请已撤回',
        'data': {
            'application': app_obj.to_dict()
        }
    })
