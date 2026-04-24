from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from app import db
from app.models import User, Contract, ContractStatus
from app.utils.contract import ContractService
from app.utils.id_verification import IDVerificationService
from app.utils.notification import NotificationService

contract = Blueprint('contract', __name__)

@contract.route('/<int:contract_id>', methods=['GET'])
@jwt_required()
def get_contract(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contract_obj = Contract.query.get(contract_id)
    
    if not contract_obj:
        return jsonify({
            'status': 'error',
            'message': '合同不存在'
        }), 404
    
    if contract_obj.tenant_id != user_id and contract_obj.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此合同'
        }), 403
    
    verification_status = IDVerificationService.verify_contract_parties(contract_obj)
    
    return jsonify({
        'status': 'success',
        'data': {
            'contract': contract_obj.to_dict(include_related=True),
            'verification_status': verification_status
        }
    })

@contract.route('/my', methods=['GET'])
@jwt_required()
def my_contracts():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    status_filter = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    contracts = ContractService.get_user_contracts(user_id)
    
    if status_filter:
        try:
            status = ContractStatus(status_filter)
            contracts = [c for c in contracts if c.status == status]
        except ValueError:
            pass
    
    total = len(contracts)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_contracts = contracts[start:end]
    
    return jsonify({
        'status': 'success',
        'data': {
            'contracts': [c.to_dict(include_related=True) for c in paginated_contracts],
            'total': total,
            'pages': (total + per_page - 1) // per_page,
            'current_page': page
        }
    })

@contract.route('/<int:contract_id>/sign', methods=['POST'])
@jwt_required()
def sign_contract(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contract_obj = Contract.query.get(contract_id)
    
    if not contract_obj:
        return jsonify({
            'status': 'error',
            'message': '合同不存在'
        }), 404
    
    if contract_obj.tenant_id != user_id and contract_obj.landlord_id != user_id:
        return jsonify({
            'status': 'error',
            'message': '无权限签署此合同'
        }), 403
    
    if contract_obj.status.value in ['signed', 'active', 'terminated', 'expired']:
        return jsonify({
            'status': 'error',
            'message': '该合同已签署完成或已终止'
        }), 400
    
    try:
        IDVerificationService.require_verification(user_id, "签署合同")
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    
    data = request.get_json() or {}
    signature_url = data.get('signature_url')
    
    try:
        ContractService.sign_contract(contract_obj, user_id, signature_url)
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    
    return jsonify({
        'status': 'success',
        'message': '合同签署成功',
        'data': {
            'contract': contract_obj.to_dict()
        }
    })

@contract.route('/<int:contract_id>/terminate', methods=['POST'])
@jwt_required()
def terminate_contract(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contract_obj = Contract.query.get(contract_id)
    
    if not contract_obj:
        return jsonify({
            'status': 'error',
            'message': '合同不存在'
        }), 404
    
    if contract_obj.tenant_id != user_id and contract_obj.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限终止此合同'
        }), 403
    
    if contract_obj.status.value not in ['signed', 'active']:
        return jsonify({
            'status': 'error',
            'message': '只能终止已签署或活跃的合同'
        }), 400
    
    data = request.get_json() or {}
    reason = data.get('reason')
    
    if not reason:
        return jsonify({
            'status': 'error',
            'message': '请提供终止原因'
        }), 400
    
    try:
        ContractService.terminate_contract(contract_obj, reason, user_id)
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    
    return jsonify({
        'status': 'success',
        'message': '合同已终止',
        'data': {
            'contract': contract_obj.to_dict()
        }
    })

@contract.route('/<int:contract_id>/verify-parties', methods=['GET'])
@jwt_required()
def verify_contract_parties(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contract_obj = Contract.query.get(contract_id)
    
    if not contract_obj:
        return jsonify({
            'status': 'error',
            'message': '合同不存在'
        }), 404
    
    if contract_obj.tenant_id != user_id and contract_obj.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此信息'
        }), 403
    
    verification_status = IDVerificationService.verify_contract_parties(contract_obj)
    
    return jsonify({
        'status': 'success',
        'data': verification_status
    })

@contract.route('/pending-signature', methods=['GET'])
@jwt_required()
def get_pending_signature_contracts():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contracts = ContractService.get_user_contracts(user_id)
    
    pending_contracts = []
    for c in contracts:
        if c.status == ContractStatus.DRAFT or c.status == ContractStatus.PENDING_SIGNATURE:
            needs_signature = False
            if c.tenant_id == user_id and not c.tenant_signed:
                needs_signature = True
            if c.landlord_id == user_id and not c.landlord_signed:
                needs_signature = True
            
            if needs_signature:
                pending_contracts.append(c)
    
    return jsonify({
        'status': 'success',
        'data': {
            'contracts': [c.to_dict(include_related=True) for c in pending_contracts],
            'count': len(pending_contracts)
        }
    })

@contract.route('/active', methods=['GET'])
@jwt_required()
def get_active_contracts():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    contracts = ContractService.get_user_contracts(user_id)
    
    active_contracts = [c for c in contracts if c.is_active()]
    
    return jsonify({
        'status': 'success',
        'data': {
            'contracts': [c.to_dict(include_related=True) for c in active_contracts],
            'count': len(active_contracts)
        }
    })
