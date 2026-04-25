from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, Property, Favorite
from app.utils.comparison import PropertyComparisonService

comparison = Blueprint('comparison', __name__)

@comparison.route('/list', methods=['GET'])
@jwt_required()
def get_comparison_lists():
    user_id = get_jwt_identity()
    
    lists = PropertyComparisonService.get_all_comparison_lists(user_id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'lists': lists
        }
    })

@comparison.route('/default', methods=['GET'])
@jwt_required()
def get_default_comparison():
    user_id = get_jwt_identity()
    
    comparison_list = PropertyComparisonService.get_comparison_list(
        user_id,
        include_details=True
    )
    
    if not comparison_list:
        return jsonify({
            'status': 'success',
            'data': {
                'list': None,
                'comparison': None
            }
        })
    
    result = PropertyComparisonService.compare_properties(user_id)
    
    return jsonify({
        'status': 'success',
        'data': {
            'list': comparison_list,
            'comparison': result.get('comparison')
        }
    })

@comparison.route('/add', methods=['POST'])
@jwt_required()
def add_to_comparison():
    user_id = get_jwt_identity()
    
    data = request.get_json() or {}
    property_id = data.get('property_id')
    list_name = data.get('list_name')
    
    if not property_id:
        return jsonify({
            'status': 'error',
            'message': '请提供房源ID'
        }), 400
    
    try:
        comparison_list = PropertyComparisonService.add_to_comparison(
            user_id=user_id,
            property_id=property_id,
            list_name=list_name
        )
        
        return jsonify({
            'status': 'success',
            'message': '已添加到对比列表',
            'data': {
                'list': comparison_list.to_dict()
            }
        })
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@comparison.route('/remove', methods=['POST'])
@jwt_required()
def remove_from_comparison():
    user_id = get_jwt_identity()
    
    data = request.get_json() or {}
    property_id = data.get('property_id')
    list_name = data.get('list_name')
    
    if not property_id:
        return jsonify({
            'status': 'error',
            'message': '请提供房源ID'
        }), 400
    
    try:
        comparison_list = PropertyComparisonService.remove_from_comparison(
            user_id=user_id,
            property_id=property_id,
            list_name=list_name
        )
        
        return jsonify({
            'status': 'success',
            'message': '已从对比列表移除',
            'data': {
                'list': comparison_list.to_dict()
            }
        })
        
    except ValueError as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@comparison.route('/compare', methods=['POST'])
@jwt_required()
def compare_properties():
    user_id = get_jwt_identity()
    
    data = request.get_json() or {}
    property_ids = data.get('property_ids')
    
    result = PropertyComparisonService.compare_properties(
        user_id=user_id,
        property_ids=property_ids
    )
    
    return jsonify({
        'status': 'success',
        'data': result
    })

@comparison.route('/clear', methods=['POST'])
@jwt_required()
def clear_comparison():
    user_id = get_jwt_identity()
    
    data = request.get_json() or {}
    list_name = data.get('list_name')
    
    comparison_list = PropertyComparisonService.get_comparison_list(
        user_id=user_id,
        list_name=list_name,
        include_details=False
    )
    
    if not comparison_list:
        return jsonify({
            'status': 'success',
            'message': '对比列表为空'
        })
    
    from app.models import ComparisonList
    list_obj = ComparisonList.query.get(comparison_list['id'])
    if list_obj:
        for item in list_obj.items.all():
            db.session.delete(item)
        db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': '对比列表已清空'
    })

@comparison.route('/toggle-favorite', methods=['POST'])
@jwt_required()
def toggle_favorite():
    user_id = get_jwt_identity()
    
    data = request.get_json() or {}
    property_id = data.get('property_id')
    
    if not property_id:
        return jsonify({
            'status': 'error',
            'message': '请提供房源ID'
        }), 400
    
    prop = Property.query.get(property_id)
    if not prop:
        return jsonify({
            'status': 'error',
            'message': '房源不存在'
        }), 404
    
    favorite = Favorite.query.filter_by(
        user_id=user_id,
        property_id=property_id
    ).first()
    
    if favorite:
        db.session.delete(favorite)
        if prop.favorite_count > 0:
            prop.favorite_count -= 1
        is_favorite = False
        message = '已取消收藏'
    else:
        favorite = Favorite(user_id=user_id, property_id=property_id)
        db.session.add(favorite)
        prop.favorite_count += 1
        is_favorite = True
        message = '已添加收藏'
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'message': message,
        'data': {
            'property_id': property_id,
            'is_favorite': is_favorite
        }
    })

@comparison.route('/favorites', methods=['GET'])
@jwt_required()
def get_favorites():
    user_id = get_jwt_identity()
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    favorites = Favorite.query.filter_by(
        user_id=user_id
    ).order_by(
        Favorite.created_at.desc()
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    properties = []
    for fav in favorites.items:
        prop = Property.query.get(fav.property_id)
        if prop:
            prop_dict = prop.to_dict(include_details=True)
            prop_dict['favorited_at'] = fav.created_at.isoformat() if fav.created_at else None
            properties.append(prop_dict)
    
    return jsonify({
        'status': 'success',
        'data': {
            'properties': properties,
            'total': favorites.total,
            'pages': favorites.pages,
            'current_page': page
        }
    })
