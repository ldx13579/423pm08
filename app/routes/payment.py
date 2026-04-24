from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import User, Contract, Payment, Receipt, PaymentStatus
from app.utils.payment import PaymentService
from app.utils.notification import NotificationService

payment = Blueprint('payment', __name__)

@payment.route('/<int:payment_id>', methods=['GET'])
@jwt_required()
def get_payment(payment_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    payment_obj = Payment.query.get(payment_id)
    
    if not payment_obj:
        return jsonify({
            'status': 'error',
            'message': '账单不存在'
        }), 404
    
    if payment_obj.tenant_id != user_id and payment_obj.contract.property.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此账单'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'payment': payment_obj.to_dict(include_related=True)
        }
    })

@payment.route('/my', methods=['GET'])
@jwt_required()
def my_payments():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    status_filter = request.args.get('status')
    contract_id = request.args.get('contract_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Payment.query
    
    if user.is_tenant():
        query = query.filter_by(tenant_id=user_id)
    elif user.is_landlord():
        query = query.join(Contract).join(Contract.property).filter(
            Contract.property.owner_id == user_id
        )
    
    if contract_id:
        query = query.filter_by(contract_id=contract_id)
    
    if status_filter:
        try:
            status = PaymentStatus(status_filter)
            query = query.filter(Payment.status == status)
        except ValueError:
            pass
    
    pagination = query.order_by(Payment.due_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'payments': [p.to_dict(include_related=True) for p in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    })

@payment.route('/contract/<int:contract_id>', methods=['GET'])
@jwt_required()
def get_contract_payments(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contract = Contract.query.get(contract_id)
    
    if not contract:
        return jsonify({
            'status': 'error',
            'message': '合同不存在'
        }), 404
    
    if contract.tenant_id != user_id and contract.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此合同的账单'
        }), 403
    
    payments = PaymentService.get_contract_payments(contract_id)
    
    total_paid = sum(p.amount + p.late_fee for p in payments if p.status == PaymentStatus.PAID)
    total_pending = sum(p.amount + p.late_fee for p in payments if p.status in [PaymentStatus.PENDING, PaymentStatus.OVERDUE])
    
    return jsonify({
        'status': 'success',
        'data': {
            'payments': [p.to_dict(include_related=True) for p in payments],
            'summary': {
                'total_count': len(payments),
                'paid_count': len([p for p in payments if p.status == PaymentStatus.PAID]),
                'pending_count': len([p for p in payments if p.status in [PaymentStatus.PENDING, PaymentStatus.OVERDUE]]),
                'total_paid': total_paid,
                'total_pending': total_pending
            }
        }
    })

@payment.route('/<int:payment_id>/pay', methods=['POST'])
@jwt_required()
def process_payment(payment_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    payment_obj = Payment.query.get(payment_id)
    
    if not payment_obj:
        return jsonify({
            'status': 'error',
            'message': '账单不存在'
        }), 404
    
    if payment_obj.tenant_id != user_id:
        return jsonify({
            'status': 'error',
            'message': '无权限支付此账单'
        }), 403
    
    if payment_obj.status != PaymentStatus.PENDING and payment_obj.status != PaymentStatus.OVERDUE:
        return jsonify({
            'status': 'error',
            'message': '该账单不是待支付状态'
        }), 400
    
    data = request.get_json() or {}
    payment_method = data.get('payment_method', 'online')
    transaction_id = data.get('transaction_id')
    
    try:
        paid_payment, receipt = PaymentService.process_payment(
            payment_obj, payment_method, transaction_id
        )
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    
    return jsonify({
        'status': 'success',
        'message': '支付成功',
        'data': {
            'payment': paid_payment.to_dict(),
            'receipt': receipt.to_dict() if receipt else None
        }
    })

@payment.route('/upcoming', methods=['GET'])
@jwt_required()
def get_upcoming_payments():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    from datetime import datetime, timedelta
    
    days_ahead = request.args.get('days', 7, type=int)
    due_date_threshold = datetime.utcnow() + timedelta(days=days_ahead)
    
    query = Payment.query.filter_by(
        tenant_id=user_id,
        status=PaymentStatus.PENDING
    ).filter(
        Payment.due_date <= due_date_threshold
    ).order_by(Payment.due_date.asc())
    
    upcoming_payments = query.all()
    
    return jsonify({
        'status': 'success',
        'data': {
            'payments': [p.to_dict(include_related=True) for p in upcoming_payments],
            'count': len(upcoming_payments)
        }
    })

@payment.route('/overdue', methods=['GET'])
@jwt_required()
def get_overdue_payments():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    query = Payment.query.filter_by(
        tenant_id=user_id,
        status=PaymentStatus.OVERDUE
    ).order_by(Payment.due_date.asc())
    
    overdue_payments = query.all()
    
    total_overdue = sum(p.total_amount for p in overdue_payments)
    
    return jsonify({
        'status': 'success',
        'data': {
            'payments': [p.to_dict(include_related=True) for p in overdue_payments],
            'count': len(overdue_payments),
            'total_overdue': total_overdue
        }
    })

@payment.route('/history', methods=['GET'])
@jwt_required()
def get_payment_history():
    user_id = get_jwt_identity()
    
    limit = request.args.get('limit', 50, type=int)
    
    payments = PaymentService.get_payment_history(user_id, limit)
    
    return jsonify({
        'status': 'success',
        'data': {
            'payments': [p.to_dict(include_related=True) for p in payments]
        }
    })

@payment.route('/receipt/<int:receipt_id>', methods=['GET'])
@jwt_required()
def get_receipt(receipt_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    receipt = Receipt.query.get(receipt_id)
    
    if not receipt:
        return jsonify({
            'status': 'error',
            'message': '收据不存在'
        }), 404
    
    if receipt.tenant_id != user_id and not user.is_admin():
        if receipt.payment and receipt.payment.contract:
            contract = receipt.payment.contract
            if contract.landlord_id != user_id:
                return jsonify({
                    'status': 'error',
                    'message': '无权限查看此收据'
                }), 403
        else:
            return jsonify({
                'status': 'error',
                'message': '无权限查看此收据'
            }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'receipt': receipt.to_dict()
        }
    })

@payment.route('/receipt/<int:receipt_id>/content', methods=['GET'])
@jwt_required()
def get_receipt_content(receipt_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    receipt = Receipt.query.get(receipt_id)
    
    if not receipt:
        return jsonify({
            'status': 'error',
            'message': '收据不存在'
        }), 404
    
    if receipt.tenant_id != user_id and not user.is_admin():
        if receipt.payment and receipt.payment.contract:
            contract = receipt.payment.contract
            if contract.landlord_id != user_id:
                return jsonify({
                    'status': 'error',
                    'message': '无权限查看此收据'
                }), 403
        else:
            return jsonify({
                'status': 'error',
                'message': '无权限查看此收据'
            }), 403
    
    content = PaymentService.get_receipt_content(receipt)
    
    if not content:
        return jsonify({
            'status': 'error',
            'message': '无法获取收据内容'
        }), 500
    
    return jsonify({
        'status': 'success',
        'data': {
            'receipt_id': receipt_id,
            'content': content
        }
    })

@payment.route('/check-overdue', methods=['POST'])
@jwt_required()
def check_overdue():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限执行此操作'
        }), 403
    
    overdue_payments = PaymentService.check_overdue_payments()
    
    return jsonify({
        'status': 'success',
        'message': f'检查完成，共有 {len(overdue_payments)} 个逾期账单',
        'data': {
            'overdue_count': len(overdue_payments)
        }
    })

@payment.route('/send-reminders', methods=['POST'])
@jwt_required()
def send_reminders():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限执行此操作'
        }), 403
    
    days_before = request.args.get('days_before', 3, type=int)
    
    upcoming_payments = PaymentService.send_due_reminders(days_before)
    
    return jsonify({
        'status': 'success',
        'message': f'已发送 {len(upcoming_payments)} 条到期提醒',
        'data': {
            'reminder_count': len(upcoming_payments)
        }
    })
