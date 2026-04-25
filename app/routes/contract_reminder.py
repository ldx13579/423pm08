from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, Contract, ContractStatus
from app.utils.contract_reminder import ContractReminderService

contract_reminder = Blueprint('contract_reminder', __name__)

@contract_reminder.route('/upcoming', methods=['GET'])
@jwt_required()
def get_upcoming_expirations():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    days_before = request.args.get('days_before', 30, type=int)
    
    user_role = None
    if user.is_landlord():
        user_role = 'landlord'
    elif user.is_tenant():
        user_role = 'tenant'
    
    contracts = ContractReminderService.get_upcoming_expiring_contracts(
        user_id=user_id,
        user_role=user_role,
        days_before=days_before
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'contracts': contracts,
            'count': len(contracts)
        }
    })

@contract_reminder.route('/contract/<int:contract_id>', methods=['GET'])
@jwt_required()
def get_contract_reminders(contract_id):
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
            'message': '无权限查看此合同的提醒'
        }), 403
    
    reminders = ContractReminderService.get_contract_reminders(contract_id)
    
    days_until_expiry = None
    if contract.end_date:
        from datetime import datetime
        days_until_expiry = (contract.end_date - datetime.utcnow()).days
    
    return jsonify({
        'status': 'success',
        'data': {
            'reminders': reminders,
            'contract_id': contract_id,
            'contract_status': contract.status.value,
            'end_date': contract.end_date.isoformat() if contract.end_date else None,
            'days_until_expiry': days_until_expiry
        }
    })

@contract_reminder.route('/check', methods=['POST'])
@jwt_required()
def check_and_send_reminders():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限执行此操作'
        }), 403
    
    sent_count = ContractReminderService.check_and_send_reminders()
    
    return jsonify({
        'status': 'success',
        'message': f'检查完成，已发送 {sent_count} 条到期提醒',
        'data': {
            'sent_count': sent_count
        }
    })

@contract_reminder.route('/dashboard', methods=['GET'])
@jwt_required()
def get_reminder_dashboard():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    user_role = None
    if user.is_landlord():
        user_role = 'landlord'
    elif user.is_tenant():
        user_role = 'tenant'
    
    upcoming_15_days = ContractReminderService.get_upcoming_expiring_contracts(
        user_id=user_id,
        user_role=user_role,
        days_before=15
    )
    
    upcoming_7_days = ContractReminderService.get_upcoming_expiring_contracts(
        user_id=user_id,
        user_role=user_role,
        days_before=7
    )
    
    upcoming_1_day = ContractReminderService.get_upcoming_expiring_contracts(
        user_id=user_id,
        user_role=user_role,
        days_before=1
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'upcoming_15_days': {
                'count': len(upcoming_15_days),
                'contracts': upcoming_15_days
            },
            'upcoming_7_days': {
                'count': len(upcoming_7_days),
                'contracts': upcoming_7_days
            },
            'upcoming_1_day': {
                'count': len(upcoming_1_day),
                'contracts': upcoming_1_day
            }
        }
    })
