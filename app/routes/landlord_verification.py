from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, LandlordVerification, LandlordVerificationStatus
from app.utils.landlord_verification import LandlordVerificationService

landlord_verification = Blueprint('landlord_verification', __name__)

@landlord_verification.route('/submit', methods=['POST'])
@jwt_required()
def submit_verification():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    if not user.is_landlord() and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '只有房东可以申请实名认证'
        }), 403
    
    id_card_front = request.files.get('id_card_front')
    id_card_back = request.files.get('id_card_back')
    property_proof_files = request.files.getlist('property_proof')
    
    if not id_card_front or id_card_front.filename == '':
        return jsonify({
            'status': 'error',
            'message': '请上传身份证正面照片'
        }), 400
    
    if not id_card_back or id_card_back.filename == '':
        return jsonify({
            'status': 'error',
            'message': '请上传身份证背面照片'
        }), 400
    
    id_number = request.form.get('id_number')
    real_name = request.form.get('real_name')
    property_proof_type = request.form.get('property_proof_type')
    additional_notes = request.form.get('additional_notes')
    
    if not id_number:
        return jsonify({
            'status': 'error',
            'message': '请输入身份证号'
        }), 400
    
    if not real_name:
        return jsonify({
            'status': 'error',
            'message': '请输入真实姓名'
        }), 400
    
    try:
        verification = LandlordVerificationService.create_verification_request(
            landlord_id=user_id,
            id_card_front_file=id_card_front,
            id_card_back_file=id_card_back,
            id_number=id_number,
            real_name=real_name,
            property_proof_files=property_proof_files if property_proof_files else None,
            property_proof_type=property_proof_type,
            additional_notes=additional_notes
        )
        
        return jsonify({
            'status': 'success',
            'message': '认证申请已提交，请等待审核',
            'data': {
                'verification': verification.to_dict()
            }
        }), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': f'提交失败: {str(e)}'
        }), 500

@landlord_verification.route('/status', methods=['GET'])
@jwt_required()
def get_verification_status():
    user_id = get_jwt_identity()
    
    status = LandlordVerificationService.get_verification_status(user_id)
    
    if not status:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': status
    })

@landlord_verification.route('/my', methods=['GET'])
@jwt_required()
def get_my_verification():
    user_id = get_jwt_identity()
    
    verification = LandlordVerificationService.get_landlord_verification(user_id)
    
    if not verification:
        return jsonify({
            'status': 'success',
            'data': {
                'verification': None,
                'is_verified': False
            }
        })
    
    is_verified = LandlordVerificationService.is_landlord_verified(user_id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'verification': verification.to_dict(include_details=True),
            'is_verified': is_verified
        }
    })

@landlord_verification.route('/pending', methods=['GET'])
@jwt_required()
def get_pending_verifications():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看待审核列表'
        }), 403
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = LandlordVerificationService.get_pending_verifications(page, per_page)
    
    return jsonify({
        'status': 'success',
        'data': {
            'verifications': [v.to_dict(include_details=True) for v in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    })

@landlord_verification.route('/<int:verification_id>', methods=['GET'])
@jwt_required()
def get_verification(verification_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    verification = LandlordVerificationService.get_verification_by_id(verification_id)
    
    if not verification:
        return jsonify({
            'status': 'error',
            'message': '认证申请不存在'
        }), 404
    
    if verification.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此认证申请'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'verification': verification.to_dict(include_details=True)
        }
    })

@landlord_verification.route('/<int:verification_id>/approve', methods=['POST'])
@jwt_required()
def approve_verification(verification_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限审核认证申请'
        }), 403
    
    data = request.get_json() or {}
    review_notes = data.get('review_notes')
    
    try:
        verification = LandlordVerificationService.approve_verification(
            verification_id=verification_id,
            reviewer_id=user_id,
            review_notes=review_notes
        )
        
        return jsonify({
            'status': 'success',
            'message': '认证已通过',
            'data': {
                'verification': verification.to_dict()
            }
        })
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@landlord_verification.route('/<int:verification_id>/reject', methods=['POST'])
@jwt_required()
def reject_verification(verification_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限审核认证申请'
        }), 403
    
    data = request.get_json() or {}
    review_notes = data.get('review_notes')
    
    if not review_notes:
        return jsonify({
            'status': 'error',
            'message': '请提供拒绝原因'
        }), 400
    
    try:
        verification = LandlordVerificationService.reject_verification(
            verification_id=verification_id,
            reviewer_id=user_id,
            review_notes=review_notes
        )
        
        return jsonify({
            'status': 'success',
            'message': '认证已拒绝',
            'data': {
                'verification': verification.to_dict()
            }
        })
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400
