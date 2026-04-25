from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from app import db
from app.models import User, Property, PropertyImage, PropertyVideo, Facility, PropertyStatus, Favorite
from app.utils.file_upload import save_image, save_video, allowed_file
from app.utils.search import PropertySearchEngine
from flask import current_app
import os

property = Blueprint('property', __name__)

@property.route('/list', methods=['GET'])
def list_properties():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        params = {}
        
        keyword = request.args.get('keyword')
        if keyword:
            params['keyword'] = keyword
        
        province = request.args.get('province')
        if province:
            params['province'] = province
        
        city = request.args.get('city')
        if city:
            params['city'] = city
        
        district = request.args.get('district')
        if district:
            params['district'] = district
        
        min_rent = request.args.get('min_rent', type=int)
        if min_rent is not None:
            params['min_rent'] = min_rent
        
        max_rent = request.args.get('max_rent', type=int)
        if max_rent is not None:
            params['max_rent'] = max_rent
        
        bedrooms = request.args.get('bedrooms')
        if bedrooms:
            params['bedrooms'] = bedrooms
        
        min_area = request.args.get('min_area', type=float)
        if min_area is not None:
            params['min_area'] = min_area
        
        max_area = request.args.get('max_area', type=float)
        if max_area is not None:
            params['max_area'] = max_area
        
        property_type = request.args.get('property_type')
        if property_type:
            params['property_type'] = property_type
        
        decoration = request.args.get('decoration')
        if decoration:
            params['decoration'] = decoration
        
        orientation = request.args.get('orientation')
        if orientation:
            params['orientation'] = orientation
        
        facility_ids = request.args.getlist('facility_ids')
        if facility_ids:
            params['facility_ids'] = facility_ids
        
        sort_by = request.args.get('sort_by')
        if sort_by:
            params['sort_by'] = sort_by
        
        result = PropertySearchEngine.search_properties(params, page, per_page)
        
        return jsonify({
            'status': 'success',
            'data': result
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@property.route('/<int:property_id>', methods=['GET'])
def get_property(property_id):
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    prop.increment_view_count()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'data': {
            'property': prop.to_dict(include_details=True)
        }
    })

@property.route('/create', methods=['POST'])
@jwt_required()
def create_property():
    from app.utils.landlord_verification import LandlordVerificationService
    
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '只有房东可以发布房源'
        }), 403
    
    if user.is_landlord() and not user.is_admin():
        if not LandlordVerificationService.is_landlord_verified(user_id):
            return jsonify({
                'status': 'error',
                'message': '您需要完成房东实名认证后才能发布房源。请先提交认证申请。',
                'code': 'VERIFICATION_REQUIRED'
            }), 403
    
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供房源信息'
        }), 400
    
    required_fields = ['title', 'province', 'city', 'district', 'address', 
                       'property_type', 'bedrooms', 'bathrooms', 'area', 'expected_rent']
    
    for field in required_fields:
        if field not in data:
            return jsonify({
                'status': 'error',
                'message': f'缺少必填字段: {field}'
            }), 400
    
    try:
        prop = Property(
            owner_id=user_id,
            title=data.get('title'),
            description=data.get('description', ''),
            province=data.get('province'),
            city=data.get('city'),
            district=data.get('district'),
            address=data.get('address'),
            latitude=data.get('latitude'),
            longitude=data.get('longitude'),
            property_type=data.get('property_type'),
            bedrooms=data.get('bedrooms'),
            living_rooms=data.get('living_rooms', 0),
            bathrooms=data.get('bathrooms'),
            kitchens=data.get('kitchens', 0),
            balconies=data.get('balconies', 0),
            area=data.get('area'),
            floor=data.get('floor'),
            total_floors=data.get('total_floors'),
            orientation=data.get('orientation'),
            decoration=data.get('decoration'),
            expected_rent=data.get('expected_rent'),
            deposit_months=data.get('deposit_months', 1),
            min_lease_months=data.get('min_lease_months', 1),
            payment_method=data.get('payment_method', 'monthly'),
            status=PropertyStatus.DRAFT
        )
        
        facility_ids = data.get('facility_ids', [])
        if facility_ids:
            for fid in facility_ids:
                facility = Facility.query.get(fid)
                if facility:
                    prop.facilities.append(facility)
        
        db.session.add(prop)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': '房源创建成功',
            'data': {
                'property_id': prop.id,
                'property': prop.to_dict()
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@property.route('/<int:property_id>/update', methods=['PUT'])
@jwt_required()
def update_property(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限修改此房源'
        }), 403
    
    data = request.get_json()
    
    if not data:
        return jsonify({
            'status': 'error',
            'message': '请提供更新信息'
        }), 400
    
    allowed_fields = [
        'title', 'description', 'province', 'city', 'district', 'address',
        'latitude', 'longitude', 'property_type', 'bedrooms', 'living_rooms',
        'bathrooms', 'kitchens', 'balconies', 'area', 'floor', 'total_floors',
        'orientation', 'decoration', 'expected_rent', 'deposit_months',
        'min_lease_months', 'payment_method'
    ]
    
    for field in allowed_fields:
        if field in data:
            setattr(prop, field, data[field])
    
    if 'facility_ids' in data:
        prop.facilities.clear()
        for fid in data['facility_ids']:
            facility = Facility.query.get(fid)
            if facility:
                prop.facilities.append(facility)
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '房源已更新',
        'data': {
            'property': prop.to_dict()
        }
    })

@property.route('/<int:property_id>/publish', methods=['POST'])
@jwt_required()
def publish_property(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限发布此房源'
        }), 403
    
    prop.publish()
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '房源已发布'
    })

@property.route('/<int:property_id>/unpublish', methods=['POST'])
@jwt_required()
def unpublish_property(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作此房源'
        }), 403
    
    prop.status = PropertyStatus.UNAVAILABLE
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '房源已下架'
    })

@property.route('/<int:property_id>/delete', methods=['DELETE'])
@jwt_required()
def delete_property(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限删除此房源'
        }), 403
    
    db.session.delete(prop)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '房源已删除'
    })

@property.route('/my', methods=['GET'])
@jwt_required()
def my_properties():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.is_landlord() and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '只有房东可以查看自己的房源'
        }), 403
    
    include_unavailable = request.args.get('include_unavailable', 'false').lower() == 'true'
    
    properties = PropertySearchEngine.get_properties_by_landlord(
        landlord_id=user_id,
        include_unavailable=include_unavailable
    )
    
    return jsonify({
        'status': 'success',
        'data': {
            'properties': properties
        }
    })

@property.route('/<int:property_id>/images', methods=['POST'])
@jwt_required()
def upload_images(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限上传图片'
        }), 403
    
    if 'images' not in request.files:
        return jsonify({
            'status': 'error',
            'message': '请选择要上传的图片'
        }), 400
    
    files = request.files.getlist('images')
    uploaded_images = []
    
    for file in files:
        if file.filename == '':
            continue
        
        allowed_exts = current_app.config.get('ALLOWED_IMAGE_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})
        if not allowed_file(file.filename, allowed_exts):
            continue
        
        result = save_image(file, 'properties')
        if result:
            is_main = len(uploaded_images) == 0 and not prop.images.filter_by(is_main=True).first()
            
            prop_image = PropertyImage(
                property_id=property_id,
                filename=result['filename'],
                url=result['url'],
                is_main=is_main,
                sort_order=len(uploaded_images)
            )
            db.session.add(prop_image)
            uploaded_images.append(prop_image.to_dict())
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': f'成功上传 {len(uploaded_images)} 张图片',
        'data': {
            'images': uploaded_images
        }
    })

@property.route('/<int:property_id>/videos', methods=['POST'])
@jwt_required()
def upload_videos(property_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop = Property.query.get(property_id)
    
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限上传视频'
        }), 403
    
    if 'videos' not in request.files:
        return jsonify({
            'status': 'error',
            'message': '请选择要上传的视频'
        }), 400
    
    files = request.files.getlist('videos')
    uploaded_videos = []
    
    for file in files:
        if file.filename == '':
            continue
        
        allowed_exts = current_app.config.get('ALLOWED_VIDEO_EXTENSIONS', {'mp4', 'webm', 'mov', 'avi'})
        if not allowed_file(file.filename, allowed_exts):
            continue
        
        result = save_video(file, 'properties')
        if result:
            prop_video = PropertyVideo(
                property_id=property_id,
                filename=result['filename'],
                url=result['url']
            )
            db.session.add(prop_video)
            uploaded_videos.append(prop_video.to_dict())
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': f'成功上传 {len(uploaded_videos)} 个视频',
        'data': {
            'videos': uploaded_videos
        }
    })

@property.route('/images/<int:image_id>/set-main', methods=['POST'])
@jwt_required()
def set_main_image(image_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop_image = PropertyImage.query.get(image_id)
    
    if not prop_image:
        return jsonify({
            'status': 'error',
            'message': '图片不存在'
        }), 404
    
    prop = prop_image.property
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限操作'
        }), 403
    
    for img in prop.images:
        img.is_main = False
    
    prop_image.is_main = True
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '已设置为主图'
    })

@property.route('/images/<int:image_id>/delete', methods=['DELETE'])
@jwt_required()
def delete_image(image_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    prop_image = PropertyImage.query.get(image_id)
    
    if not prop_image:
        return jsonify({
            'status': 'error',
            'message': '图片不存在'
        }), 404
    
    prop = prop_image.property
    if prop.owner_id != user_id and not user.is_admin():
        return jsonify({
            'status': 'error',
            'message': '无权限删除'
        }), 403
    
    db.session.delete(prop_image)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '图片已删除'
    })

@property.route('/favorites', methods=['GET'])
@jwt_required()
def get_favorites():
    user_id = get_jwt_identity()
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    favorites = Favorite.query.filter_by(user_id=user_id).order_by(
        Favorite.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    properties = []
    for fav in favorites.items:
        prop = Property.query.get(fav.property_id)
        if prop:
            properties.append(prop.to_dict(include_details=True))
    
    return jsonify({
        'status': 'success',
        'data': {
            'properties': properties,
            'total': favorites.total,
            'pages': favorites.pages,
            'current_page': page
        }
    })

@property.route('/<int:property_id>/favorite', methods=['POST'])
@jwt_required()
def add_favorite(property_id):
    user_id = get_jwt_identity()
    
    prop = Property.query.get(property_id)
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    existing = Favorite.query.filter_by(user_id=user_id, property_id=property_id).first()
    if existing:
        return jsonify({
            'status': 'error',
            'message': '已收藏此房源'
        }), 400
    
    favorite = Favorite(user_id=user_id, property_id=property_id)
    db.session.add(favorite)
    
    prop.favorite_count += 1
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '已添加收藏'
    })

@property.route('/<int:property_id>/favorite', methods=['DELETE'])
@jwt_required()
def remove_favorite(property_id):
    user_id = get_jwt_identity()
    
    favorite = Favorite.query.filter_by(user_id=user_id, property_id=property_id).first()
    if not favorite:
        return jsonify({
            'status': 'error',
            'message': '未收藏此房源'
        }), 404
    
    prop = favorite.property
    if prop and prop.favorite_count > 0:
        prop.favorite_count -= 1
    
    db.session.delete(favorite)
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '已取消收藏'
    })

@property.route('/facilities', methods=['GET'])
def get_facilities():
    facilities = Facility.query.order_by(Facility.category, Facility.name).all()
    
    facilities_by_category = {}
    for f in facilities:
        category = f.category or '其他'
        if category not in facilities_by_category:
            facilities_by_category[category] = []
        facilities_by_category[category].append(f.to_dict())
    
    return jsonify({
        'status': 'success',
        'data': {
            'facilities': facilities_by_category
        }
    })
