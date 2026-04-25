from datetime import datetime
from app import db
from app.models import ComparisonList, ComparisonItem, Property, Favorite

class PropertyComparisonService:
    
    @staticmethod
    def get_or_create_comparison_list(user_id, name=None):
        list_name = name or '对比列表'
        
        comparison_list = ComparisonList.query.filter_by(
            user_id=user_id,
            name=list_name
        ).first()
        
        if not comparison_list:
            comparison_list = ComparisonList(
                user_id=user_id,
                name=list_name
            )
            db.session.add(comparison_list)
            db.session.commit()
        
        return comparison_list
    
    @staticmethod
    def add_to_comparison(user_id, property_id, list_name=None):
        prop = Property.query.get(property_id)
        if not prop:
            raise ValueError("房源不存在")
        
        comparison_list = PropertyComparisonService.get_or_create_comparison_list(user_id, list_name)
        
        if comparison_list.items.count() >= 10:
            raise ValueError("对比列表最多只能添加10个房源")
        
        added = comparison_list.add_property(property_id)
        
        if not added:
            raise ValueError("该房源已在对比列表中")
        
        db.session.commit()
        
        return comparison_list
    
    @staticmethod
    def remove_from_comparison(user_id, property_id, list_name=None):
        list_name = list_name or '对比列表'
        
        comparison_list = ComparisonList.query.filter_by(
            user_id=user_id,
            name=list_name
        ).first()
        
        if not comparison_list:
            raise ValueError("对比列表不存在")
        
        removed = comparison_list.remove_property(property_id)
        
        if not removed:
            raise ValueError("该房源不在对比列表中")
        
        db.session.commit()
        
        return comparison_list
    
    @staticmethod
    def get_comparison_list(user_id, list_name=None, include_details=True):
        list_name = list_name or '对比列表'
        
        comparison_list = ComparisonList.query.filter_by(
            user_id=user_id,
            name=list_name
        ).first()
        
        if not comparison_list:
            return None
        
        return comparison_list.to_dict(include_properties=include_details)
    
    @staticmethod
    def get_all_comparison_lists(user_id):
        lists = ComparisonList.query.filter_by(
            user_id=user_id
        ).order_by(ComparisonList.updated_at.desc()).all()
        
        return [lst.to_dict() for lst in lists]
    
    @staticmethod
    def delete_comparison_list(user_id, list_name=None):
        list_name = list_name or '对比列表'
        
        comparison_list = ComparisonList.query.filter_by(
            user_id=user_id,
            name=list_name
        ).first()
        
        if not comparison_list:
            raise ValueError("对比列表不存在")
        
        db.session.delete(comparison_list)
        db.session.commit()
        
        return True
    
    @staticmethod
    def compare_properties(user_id, property_ids=None):
        if property_ids is None:
            comparison_list = PropertyComparisonService.get_comparison_list(user_id)
            if not comparison_list:
                return {'properties': [], 'comparison': None}
            properties = comparison_list.get('properties', [])
        else:
            properties = []
            for pid in property_ids:
                prop = Property.query.get(pid)
                if prop:
                    properties.append(prop.to_dict(include_details=True))
        
        if not properties:
            return {'properties': [], 'comparison': None}
        
        comparison = PropertyComparisonService._generate_comparison_data(properties)
        
        return {
            'properties': properties,
            'comparison': comparison
        }
    
    @staticmethod
    def _generate_comparison_data(properties):
        if not properties:
            return None
        
        comparison = {
            'total_count': len(properties),
            'basic_info': [],
            'price_info': [],
            'layout_info': [],
            'facility_info': [],
            'differences': []
        }
        
        all_facilities = set()
        for prop in properties:
            if 'facilities' in prop:
                for f in prop['facilities']:
                    all_facilities.add(f['name'])
        
        all_facilities = sorted(list(all_facilities))
        
        for prop in properties:
            comparison['basic_info'].append({
                'id': prop.get('id'),
                'title': prop.get('title'),
                'main_image_url': prop.get('main_image_url'),
                'location': f"{prop.get('city', '')} {prop.get('district', '')}"
            })
            
            comparison['price_info'].append({
                'id': prop.get('id'),
                'expected_rent': prop.get('expected_rent'),
                'deposit_months': prop.get('deposit_months'),
                'min_lease_months': prop.get('min_lease_months'),
                'price_per_sqm': round(prop.get('expected_rent', 0) / prop.get('area', 1), 2) if prop.get('area') and prop.get('area') > 0 else None
            })
            
            comparison['layout_info'].append({
                'id': prop.get('id'),
                'area': prop.get('area'),
                'bedrooms': prop.get('bedrooms'),
                'living_rooms': prop.get('living_rooms'),
                'bathrooms': prop.get('bathrooms'),
                'floor': prop.get('floor'),
                'total_floors': prop.get('total_floors'),
                'orientation': prop.get('orientation'),
                'decoration': prop.get('decoration')
            })
            
            prop_facilities = set()
            if 'facilities' in prop:
                for f in prop['facilities']:
                    prop_facilities.add(f['name'])
            
            facility_status = {}
            for f in all_facilities:
                facility_status[f] = f in prop_facilities
            
            comparison['facility_info'].append({
                'id': prop.get('id'),
                'facilities': facility_status
            })
        
        differences = PropertyComparisonService._find_differences(properties)
        comparison['differences'] = differences
        
        return comparison
    
    @staticmethod
    def _find_differences(properties):
        if len(properties) < 2:
            return []
        
        differences = []
        
        rents = [p.get('expected_rent', 0) for p in properties]
        min_rent = min(rents)
        max_rent = max(rents)
        
        if min_rent != max_rent:
            min_index = rents.index(min_rent)
            max_index = rents.index(max_rent)
            differences.append({
                'category': 'price',
                'field': 'expected_rent',
                'label': '月租金',
                'min_value': min_rent,
                'max_value': max_rent,
                'diff': max_rent - min_rent,
                'cheapest_property': {
                    'id': properties[min_index].get('id'),
                    'title': properties[min_index].get('title'),
                    'value': min_rent
                },
                'most_expensive_property': {
                    'id': properties[max_index].get('id'),
                    'title': properties[max_index].get('title'),
                    'value': max_rent
                }
            })
        
        areas = [p.get('area', 0) for p in properties]
        min_area = min(areas)
        max_area = max(areas)
        
        if min_area != max_area:
            differences.append({
                'category': 'layout',
                'field': 'area',
                'label': '面积',
                'min_value': min_area,
                'max_value': max_area,
                'diff': max_area - min_area
            })
        
        bedrooms_list = [p.get('bedrooms', 0) for p in properties]
        if len(set(bedrooms_list)) > 1:
            differences.append({
                'category': 'layout',
                'field': 'bedrooms',
                'label': '户型',
                'values': [{'id': p.get('id'), 'value': f"{p.get('bedrooms')}室{p.get('living_rooms')}厅"} for p in properties]
            })
        
        all_facility_sets = []
        for prop in properties:
            facilities = set()
            if 'facilities' in prop:
                for f in prop['facilities']:
                    facilities.add(f['name'])
            all_facility_sets.append(facilities)
        
        if all_facility_sets:
            all_facilities = set().union(*all_facility_sets)
            
            unique_facilities = []
            for facility in all_facilities:
                has_facility = [facility in fs for fs in all_facility_sets]
                if any(has_facility) and not all(has_facility):
                    unique_facilities.append({
                        'name': facility,
                        'properties_with': [
                            {'id': properties[i].get('id'), 'title': properties[i].get('title')}
                            for i in range(len(properties))
                            if facility in all_facility_sets[i]
                        ],
                        'properties_without': [
                            {'id': properties[i].get('id'), 'title': properties[i].get('title')}
                            for i in range(len(properties))
                            if facility not in all_facility_sets[i]
                        ]
                    })
            
            if unique_facilities:
                differences.append({
                    'category': 'facilities',
                    'field': 'unique_facilities',
                    'label': '配置差异',
                    'unique_facilities': unique_facilities
                })
        
        return differences
