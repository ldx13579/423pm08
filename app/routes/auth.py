from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from app import db
from app.models import User, UserRole, UserStatus, VerificationStatus
from app.utils.id_verification import IDVerificationService
from app.utils.notification import NotificationService
from datetime import datetime

auth = Blueprint('auth', __name__)

@auth.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供注册信息'
        }), 400
    
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    phone = data.get('phone')
    role = data.get('role', 'tenant')
    
    if not all([username, email, password]):
        return jsonify({
            'status': 'error',
            'message': '用户名、邮箱和密码为必填项'
        }), 400
    
    if User.query.filter_by(username=username).first():
        return jsonify({
            'status': 'error',
            'message': '用户名已存在'
        }), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({
            'status': 'error',
            'message': '邮箱已被注册'
        }), 400
    
    if phone and User.query.filter_by(phone=phone).first():
        return jsonify({
            'status': 'error',
            'message': '手机号已被注册'
        }), 400
    
    try:
        user_role = UserRole(role)
    except ValueError:
        return jsonify({
            'status': 'error',
            'message': '无效的用户角色'
        }), 400
    
    user = User(
        username=username,
        email=email,
        phone=phone,
        role=user_role,
        status=UserStatus.ACTIVE,
        id_verification_status=VerificationStatus.PENDING
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'status': 'success',
        'message': '注册成功',
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    }), 201

@auth.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供登录信息'
        }), 400
    
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    user = None
    if username:
        user = User.query.filter_by(username=username).first()
    elif email:
        user = User.query.filter_by(email=email).first()
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 401
    
    if not user.check_password(password):
        return jsonify({
            'status': 'error',
            'message': '密码错误'
        }), 401
    
    if user.status != UserStatus.ACTIVE:
        return jsonify({
            'status': 'error',
            'message': '账户已被禁用，请联系管理员'
        }), 403
    
    login_user(user)
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    unread_count = NotificationService.get_unread_count(user.id)
    
    return jsonify({
        'status': 'success',
        'message': '登录成功',
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token,
            'unread_notifications': unread_count
        }
    })

@auth.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({
        'status': 'success',
        'message': '已登出'
    })

@auth.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 401
    
    new_access_token = create_access_token(identity=user.id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'access_token': new_access_token
        }
    })

@auth.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    verification_status = IDVerificationService.get_verification_status(user.id)
    unread_count = NotificationService.get_unread_count(user.id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'user': user.to_dict(),
            'verification_status': verification_status,
            'unread_notifications': unread_count
        }
    })

@auth.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    data = request.get_json()
    
    allowed_fields = ['phone', 'avatar']
    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '个人信息已更新',
        'data': {
            'user': user.to_dict()
        }
    })

@auth.route('/verify-identity', methods=['POST'])
@jwt_required()
def verify_identity():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供身份信息'
        }), 400
    
    id_number = data.get('id_number')
    real_name = data.get('real_name')
    id_photo_url = data.get('id_photo_url')
    
    if not all([id_number, real_name]):
        return jsonify({
            'status': 'error',
            'message': '身份证号和真实姓名为必填项'
        }), 400
    
    try:
        result = IDVerificationService.verify_id_card(
            user_id=user_id,
            id_number=id_number,
            real_name=real_name,
            id_photo_url=id_photo_url
        )
        
        return jsonify({
            'status': 'success' if result['status'] == 'success' or result['status'] == 'already_verified' else 'error',
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@auth.route('/verification-status', methods=['GET'])
@jwt_required()
def verification_status():
    user_id = get_jwt_identity()
    status = IDVerificationService.get_verification_status(user_id)
    
    if not status:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'status': 'success',
        'data': status
    })

@auth.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 'error',
            'message': '用户不存在'
        }), 404
    
    data = request.get_json()
    
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    if not all([old_password, new_password]):
        return jsonify({
            'status': 'error',
            'message': '请提供原密码和新密码'
        }), 400
    
    if not user.check_password(old_password):
        return jsonify({
            'status': 'error',
            'message': '原密码错误'
        }), 400
    
    user.set_password(new_password)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '密码已更新'
    })

@auth.route('/notifications', methods=['GET'])
@jwt_required()
def get_notifications():
    user_id = get_jwt_identity()
    
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    limit = request.args.get('limit', 20, type=int)
    
    notifications = NotificationService.get_user_notifications(
        user_id=user_id,
        unread_only=unread_only,
        limit=limit
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'notifications': [n.to_dict() for n in notifications]
        }
    })

@auth.route('/notifications/read-all', methods=['POST'])
@jwt_required()
def mark_all_notifications_read():
    user_id = get_jwt_identity()
    NotificationService.mark_all_as_read(user_id)
    
    return jsonify({
        'status': 'success',
        'message': '所有通知已标记为已读'
    })

@auth.route('/notifications/<int:notification_id>/read', methods=['POST'])
@jwt_required()
def mark_notification_read(notification_id):
    user_id = get_jwt_identity()
    
    from app.models import Notification
    notification = Notification.query.filter_by(id=notification_id, user_id=user_id).first()
    
    if not notification:
        return jsonify({
            'status': 'error',
            'message': '通知不存在'
        }), 404
    
    notification.mark_as_read()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '通知已标记为已读'
    })
