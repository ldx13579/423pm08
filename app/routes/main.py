from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.utils.search import PropertySearchEngine

main = Blueprint('main', __name__)

@main.route('/')
def index():
    return jsonify({
        'status': 'success',
        'message': '房屋租赁平台 API',
        'version': '1.0.0'
    })

@main.route('/health')
def health():
    return jsonify({
        'status': 'healthy'
    })

@main.route('/home')
def home():
    recommended_properties = PropertySearchEngine.get_recommended_properties(limit=6)
    newest_properties = PropertySearchEngine.get_newest_properties(limit=6)
    filter_options = PropertySearchEngine.get_filter_options()
    
    return jsonify({
        'status': 'success',
        'data': {
            'recommended_properties': recommended_properties,
            'newest_properties': newest_properties,
            'filter_options': filter_options
        }
    })

@main.route('/search')
def search():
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

@main.route('/filter-options')
def filter_options():
    options = PropertySearchEngine.get_filter_options()
    return jsonify({
        'status': 'success',
        'data': options
    })

@main.route('/recommended')
def recommended():
    limit = request.args.get('limit', 10, type=int)
    properties = PropertySearchEngine.get_recommended_properties(limit=limit)
    
    return jsonify({
        'status': 'success',
        'data': {
            'properties': properties
        }
    })

@main.route('/newest')
def newest():
    limit = request.args.get('limit', 10, type=int)
    properties = PropertySearchEngine.get_newest_properties(limit=limit)
    
    return jsonify({
        'status': 'success',
        'data': {
            'properties': properties
        }
    })
