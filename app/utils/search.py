from sqlalchemy import and_, or_
from app.models import Property, PropertyStatus, Facility, property_facility
from app import db

class PropertySearchEngine:
    
    @staticmethod
    def search_properties(params, page=1, per_page=20):
        query = Property.query.filter(
            Property.status == PropertyStatus.AVAILABLE
        )
        
        if params.get('keyword'):
            keyword = params['keyword']
            query = query.filter(
                or_(
                    Property.title.contains(keyword),
                    Property.description.contains(keyword),
                    Property.address.contains(keyword)
                )
            )
        
        if params.get('province'):
            query = query.filter(Property.province == params['province'])
        
        if params.get('city'):
            query = query.filter(Property.city == params['city'])
        
        if params.get('district'):
            query = query.filter(Property.district == params['district'])
        
        if params.get('min_rent') is not None:
            query = query.filter(Property.expected_rent >= params['min_rent'])
        
        if params.get('max_rent') is not None:
            query = query.filter(Property.expected_rent <= params['max_rent'])
        
        if params.get('bedrooms'):
            bedrooms = params['bedrooms']
            if bedrooms == '5+':
                query = query.filter(Property.bedrooms >= 5)
            else:
                try:
                    query = query.filter(Property.bedrooms == int(bedrooms))
                except ValueError:
                    pass
        
        if params.get('min_area') is not None:
            query = query.filter(Property.area >= params['min_area'])
        
        if params.get('max_area') is not None:
            query = query.filter(Property.area <= params['max_area'])
        
        if params.get('property_type'):
            query = query.filter(Property.property_type == params['property_type'])
        
        if params.get('decoration'):
            query = query.filter(Property.decoration == params['decoration'])
        
        if params.get('orientation'):
            query = query.filter(Property.orientation == params['orientation'])
        
        if params.get('facility_ids'):
            facility_ids = params['facility_ids']
            if isinstance(facility_ids, list) and len(facility_ids) > 0:
                for facility_id in facility_ids:
                    try:
                        fid = int(facility_id)
                        query = query.filter(
                            Property.facilities.any(id=fid)
                        )
                    except (ValueError, TypeError):
                        pass
        
        sort_by = params.get('sort_by', 'newest')
        if sort_by == 'newest':
            query = query.order_by(Property.published_at.desc())
        elif sort_by == 'price_asc':
            query = query.order_by(Property.expected_rent.asc())
        elif sort_by == 'price_desc':
            query = query.order_by(Property.expected_rent.desc())
        elif sort_by == 'area_asc':
            query = query.order_by(Property.area.asc())
        elif sort_by == 'area_desc':
            query = query.order_by(Property.area.desc())
        elif sort_by == 'popular':
            query = query.order_by(Property.view_count.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'properties': [p.to_dict(include_details=True) for p in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page,
            'per_page': per_page,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    
    @staticmethod
    def get_filter_options():
        cities = db.session.query(Property.city).distinct().all()
        cities = [c[0] for c in cities if c[0]]
        
        districts = db.session.query(Property.district).distinct().all()
        districts = [d[0] for d in districts if d[0]]
        
        property_types = db.session.query(Property.property_type).distinct().all()
        property_types = [t[0] for t in property_types if t[0]]
        
        decorations = db.session.query(Property.decoration).distinct().all()
        decorations = [d[0] for d in decorations if d[0]]
        
        orientations = db.session.query(Property.orientation).distinct().all()
        orientations = [o[0] for o in orientations if o[0]]
        
        min_rent = db.session.query(db.func.min(Property.expected_rent)).scalar() or 0
        max_rent = db.session.query(db.func.max(Property.expected_rent)).scalar() or 100000
        
        min_area = db.session.query(db.func.min(Property.area)).scalar() or 0
        max_area = db.session.query(db.func.max(Property.area)).scalar() or 1000
        
        facilities = Facility.query.order_by(Facility.category, Facility.name).all()
        
        facilities_by_category = {}
        for f in facilities:
            category = f.category or '其他'
            if category not in facilities_by_category:
                facilities_by_category[category] = []
            facilities_by_category[category].append(f.to_dict())
        
        return {
            'cities': cities,
            'districts': districts,
            'property_types': property_types,
            'decorations': decorations,
            'orientations': orientations,
            'rent_range': {
                'min': int(min_rent),
                'max': int(max_rent)
            },
            'area_range': {
                'min': int(min_area),
                'max': int(max_area)
            },
            'facilities': facilities_by_category,
            'bedroom_options': [
                {'value': '1', 'label': '1室'},
                {'value': '2', 'label': '2室'},
                {'value': '3', 'label': '3室'},
                {'value': '4', 'label': '4室'},
                {'value': '5+', 'label': '5室及以上'}
            ]
        }
    
    @staticmethod
    def get_recommended_properties(limit=10, user_id=None):
        query = Property.query.filter(
            Property.status == PropertyStatus.AVAILABLE
        )
        
        query = query.order_by(
            Property.view_count.desc(),
            Property.published_at.desc()
        )
        
        properties = query.limit(limit).all()
        
        return [p.to_dict(include_details=True) for p in properties]
    
    @staticmethod
    def get_newest_properties(limit=10):
        query = Property.query.filter(
            Property.status == PropertyStatus.AVAILABLE
        ).order_by(
            Property.published_at.desc()
        )
        
        properties = query.limit(limit).all()
        
        return [p.to_dict(include_details=True) for p in properties]
    
    @staticmethod
    def get_properties_by_landlord(landlord_id, include_unavailable=False):
        query = Property.query.filter_by(owner_id=landlord_id)
        
        if not include_unavailable:
            query = query.filter(
                Property.status.in_([PropertyStatus.AVAILABLE, PropertyStatus.RENTED])
            )
        
        properties = query.order_by(Property.created_at.desc()).all()
        
        return [p.to_dict(include_details=True) for p in properties]
