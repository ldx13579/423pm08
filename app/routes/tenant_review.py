from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, Contract, ContractStatus, TenantReview
from app.utils.tenant_review import TenantReviewService

tenant_review = Blueprint('tenant_review', __name__)

@tenant_review.route('/pending', methods=['GET'])
@jwt_required()
def get_pending_reviews():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '只有房东可以查看待评价合同'
        }), 403
    
    pending_contracts = TenantReviewService.get_pending_review_contracts(user_id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'pending_contracts': pending_contracts,
            'count': len(pending_contracts)
        }
    })

@tenant_review.route('/create', methods=['POST'])
@jwt_required()
def create_review():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '只有房东可以评价租客'
        }), 403
    
    data = request.get_json() or {}
    
    contract_id = data.get('contract_id')
    payment_score = data.get('payment_score', 5)
    cleanliness_score = data.get('cleanliness_score', 5)
    communication_score = data.get('communication_score', 5)
    comment = data.get('comment')
    is_anonymous = data.get('is_anonymous', False)
    
    if not contract_id:
        return jsonify({
            'status': 'error',
            'message': '请提供合同ID'
        }), 400
    
    try:
        review = TenantReviewService.create_review(
            landlord_id=user_id,
            contract_id=contract_id,
            payment_score=payment_score,
            cleanliness_score=cleanliness_score,
            communication_score=communication_score,
            comment=comment,
            is_anonymous=is_anonymous
        )
        
        return jsonify({
            'status': 'success',
            'message': '评价已提交',
            'data': {
                'review': review.to_dict(include_details=True)
            }
        }), 201
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@tenant_review.route('/tenant/<int:tenant_id>', methods=['GET'])
@jwt_required()
def get_tenant_reviews(tenant_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin() and user_id != tenant_id:
        return jsonify({
            'status': 'error',
            'message': '无权限查看此租客的评价'
        }), 403
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = TenantReviewService.get_tenant_reviews(tenant_id, page, per_page)
    
    avg_score, review_count = TenantReviewService.get_tenant_average_score(tenant_id)
    
    credit_profile = TenantReviewService.get_tenant_credit(tenant_id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'reviews': [r.to_dict(include_details=True) for r in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page,
            'average_score': round(avg_score, 1),
            'review_count': review_count,
            'credit_profile': credit_profile.to_dict() if credit_profile else None
        }
    })

@tenant_review.route('/my-reviews', methods=['GET'])
@jwt_required()
def get_my_reviews():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    if user.is_landlord():
        pagination = TenantReviewService.get_landlord_reviews(user_id, page, per_page)
    else:
        pagination = TenantReviewService.get_tenant_reviews(user_id, page, per_page)
    
    return jsonify({
        'status': 'success',
        'data': {
            'reviews': [r.to_dict(include_details=True) for r in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    })

@tenant_review.route('/contract/<int:contract_id>', methods=['GET'])
@jwt_required()
def get_contract_review(contract_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    review = TenantReviewService.get_contract_review(contract_id)
    
    if not review:
        return jsonify({
            'status': 'success',
            'data': {
                'review': None
            }
        })
    
    if review.tenant_id != user_id and review.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此评价'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'review': review.to_dict(include_details=True)
        }
    })

@tenant_review.route('/<int:review_id>', methods=['GET'])
@jwt_required()
def get_review(review_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    review = TenantReviewService.get_review_by_id(review_id)
    
    if not review:
        return jsonify({
            'status': 'error',
            'message': '评价不存在'
        }), 404
    
    if review.tenant_id != user_id and review.landlord_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限查看此评价'
        }), 403
    
    return jsonify({
        'status': 'success',
        'data': {
            'review': review.to_dict(include_details=True)
        }
    })

@tenant_review.route('/credit/<int:tenant_id>', methods=['GET'])
@jwt_required()
def get_tenant_credit(tenant_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin() and user_id != tenant_id:
        return jsonify({
            'status': 'error',
            'message': '无权限查看此租客的信用信息'
        }), 403
    
    credit_profile = TenantReviewService.get_tenant_credit(tenant_id)
    
    if not credit_profile:
        return jsonify({
            'status': 'success',
            'data': {
                'credit_profile': None
            }
        })
    
    return jsonify({
        'status': 'success',
        'data': {
            'credit_profile': credit_profile.to_dict()
        }
    })
