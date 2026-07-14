from flask import Flask, render_template, request, jsonify
import pandas as pd
import folium
from folium.plugins import MarkerCluster
import overpy
from geopy.distance import geodesic
import json
import os
from datetime import datetime
import numpy as np

app = Flask(__name__)

# Global variables
data = None
poi_data = None

def load_data():
    """Load and prepare branch data"""
    global data
    try:
        data = pd.read_csv("cabang.csv", sep=";")
        data.columns = data.columns.str.strip()
        data['latitude'] = data['latitude'].astype(str).str.replace(',', '.').astype(float)
        data['longitude'] = data['longitude'].astype(str).str.replace(',', '.').astype(float)
        return True
    except Exception as e:
        print(f"Error loading data: {e}")
        return False

def calculate_nearest_branches():
    """Calculate distances between all branches and find nearest neighbors"""
    if data is None:
        return {}
    
    branch_distances = {}
    
    for idx, branch in data.iterrows():
        distances = []
        for idx2, other_branch in data.iterrows():
            if idx != idx2:
                dist = geodesic(
                    (branch['latitude'], branch['longitude']),
                    (other_branch['latitude'], other_branch['longitude'])
                ).meters
                distances.append({
                    'branch': other_branch['nama_cabang'],
                    'distance': round(dist, 2),
                    'lat': other_branch['latitude'],
                    'lon': other_branch['longitude']
                })
        
        # Sort by distance and get nearest 3
        distances.sort(key=lambda x: x['distance'])
        branch_distances[branch['nama_cabang']] = {
            'lat': branch['latitude'],
            'lon': branch['longitude'],
            'nearest': distances[:3]
        }
    
    return branch_distances

def get_poi_data(lat, lon, radius=2000):
    """Get POI data using Overpass API with detailed categorization"""
    api = overpy.Overpass()
    query = f"""
    [out:json][timeout:300];
    (
        node(around:{radius},{lat},{lon})["amenity"~"bank|hospital|school|university|police|post_office|library|pharmacy|clinic|doctors"];
        node(around:{radius},{lat},{lon})["highway"~"bus_stop|station"];
        node(around:{radius},{lat},{lon})["public_transport"];
        node(around:{radius},{lat},{lon})["railway"~"station|halt"];
        node(around:{radius},{lat},{lon})["shop"];
        node(around:{radius},{lat},{lon})["office"~"company|government|financial|insurance"];
        node(around:{radius},{lat},{lon})["tourism"];
        node(around:{radius},{lat},{lon})["amenity"~"restaurant|cafe|bar|fast_food"];
        node(around:{radius},{lat},{lon})["name"~"bank|atm",i];
    );
    out body;
    """
    
    try:
        result = api.query(query)
        poi_list = []
        seen_pois = set()
        
        for node in result.nodes:
            poi_name = node.tags.get('name', '').strip()
            if not poi_name or 'maybank' in poi_name.lower():
                continue
            
            # Categorize POI
            category = (
                node.tags.get('amenity') or 
                node.tags.get('shop') or 
                node.tags.get('office') or 
                node.tags.get('railway') or 
                node.tags.get('highway') or
                'other'
            )
            
            # Calculate distance
            distance = int(geodesic((lat, lon), (node.lat, node.lon)).meters)
            
            # Check for duplicates
            location_key = (poi_name.lower(), category, round(node.lat, 6), round(node.lon, 6))
            if location_key in seen_pois:
                continue
            seen_pois.add(location_key)
            
            # Detect banks
            is_bank = ('bank' in poi_name.lower() or category == 'bank') and 'maybank' not in poi_name.lower()
            
            # Additional details
            details = {
                'name': poi_name,
                'category': category,
                'lat': node.lat,
                'lon': node.lon,
                'distance': distance,
                'is_bank': is_bank
            }
            
            poi_list.append(details)
        
        # Sort by distance
        poi_list.sort(key=lambda x: x['distance'])
        return poi_list
    except Exception as e:
        print(f"Error getting POI data: {e}")
        return []

def create_overview_map():
    """Create overview map with all branches and connections"""
    if data is None:
        return None
    
    # Center map
    center_lat = data['latitude'].mean()
    center_lon = data['longitude'].mean()
    
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles='CartoDB positron'
    )
    
    # Add branch markers
    for idx, row in data.iterrows():
        folium.Marker(
            [row['latitude'], row['longitude']],
            popup=folium.Popup(f"""
                <div style="font-family: Arial; font-size: 12px;">
                    <b style="color: #FF6B35;">{row['nama_cabang']}</b><br>
                    <small>Lat: {row['latitude']:.6f}<br>
                    Lon: {row['longitude']:.6f}</small>
                </div>
            """, max_width=200),
            icon=folium.Icon(color='orange', icon='building', prefix='fa')
        ).add_to(m)
    
    # Add connections to nearest branches
    branch_distances = calculate_nearest_branches()
    
    for branch_name, branch_info in branch_distances.items():
        # Draw line to nearest branch only
        if branch_info['nearest']:
            nearest = branch_info['nearest'][0]
            folium.PolyLine(
                locations=[
                    [branch_info['lat'], branch_info['lon']],
                    [nearest['lat'], nearest['lon']]
                ],
                color='#FF6B35',
                weight=2,
                opacity=0.7,
                popup=f"{branch_name} ↔ {nearest['branch']}<br>Distance: {nearest['distance']:.0f}m"
            ).add_to(m)
    
    return m._repr_html_()

def create_branch_detail_map(branch_name):
    """Create detailed map for specific branch with POI"""
    if data is None:
        return None, {}
    
    branch_data = data[data['nama_cabang'] == branch_name]
    if branch_data.empty:
        return None, {}
    
    branch = branch_data.iloc[0]
    
    # Create map
    m = folium.Map(
        location=[branch['latitude'], branch['longitude']],
        zoom_start=15,
        tiles='CartoDB positron'
    )
    
    # Add branch marker
    folium.Marker(
        [branch['latitude'], branch['longitude']],
        popup=f"<b style='color: #FF6B35;'>{branch_name}</b>",
        icon=folium.Icon(color='blue', icon='building-o', prefix='fa')
    ).add_to(m)
    
    # Add radius circle
    folium.Circle(
        location=[branch['latitude'], branch['longitude']],
        radius=2000,
        color='#FF6B35',
        fill=True,
        fill_opacity=0.1,
        popup="2km radius"
    ).add_to(m)
    
    # Get POI data
    poi_list = get_poi_data(branch['latitude'], branch['longitude'])
    
    # Create marker clusters
    poi_cluster = MarkerCluster(name='Points of Interest').add_to(m)
    competitor_group = folium.FeatureGroup(name='Competitor Banks').add_to(m)
    
    # Categorize POIs
    poi_stats = {
        'total_poi': len(poi_list),
        'banks': 0,
        'shopping': 0,
        'business_office': 0,
        'healthcare': 0,
        'education': 0,
        'transportation': 0,
        'others': 0
    }
    
    for poi in poi_list:
        # Create marker
        color = 'red' if poi['is_bank'] else 'green'
        icon = 'money' if poi['is_bank'] else 'info-sign'
        
        marker = folium.Marker(
            [poi['lat'], poi['lon']],
            popup=folium.Popup(f"""
                <div style="font-family: Arial; font-size: 11px;">
                    <b style="color: #FF6B35;">{poi['name']}</b><br>
                    Category: {poi['category']}<br>
                    Distance: {poi['distance']}m
                </div>
            """, max_width=200),
            icon=folium.Icon(color=color, icon=icon, prefix='fa')
        )
        
        if poi['is_bank']:
            marker.add_to(competitor_group)
            poi_stats['banks'] += 1
        else:
            marker.add_to(poi_cluster)
        
        # Categorize for stats
        if poi['category'] in ['shop', 'supermarket', 'mall', 'store', 'retail']:
            poi_stats['shopping'] += 1
        elif poi['category'] in ['office', 'company', 'government', 'financial', 'insurance']:
            poi_stats['business_office'] += 1
        elif poi['category'] in ['hospital', 'pharmacy', 'clinic', 'doctors']:
            poi_stats['healthcare'] += 1
        elif poi['category'] in ['school', 'university', 'library']:
            poi_stats['education'] += 1
        elif poi['category'] in ['bus_stop', 'station', 'railway']:
            poi_stats['transportation'] += 1
        else:
            poi_stats['others'] += 1
    
    # Add layer control
    folium.LayerControl().add_to(m)
    
    return m._repr_html_(), poi_stats

def analyze_branch_relocation():
    """Analyze potential branch relocation/merger opportunities"""
    if data is None:
        return []
    
    branch_distances = calculate_nearest_branches()
    relocation_recommendations = []
    
    for branch_name, branch_info in branch_distances.items():
        if branch_info['nearest']:
            nearest_distance = branch_info['nearest'][0]['distance']
            
            # If nearest branch is within 1km, consider merger
            if nearest_distance < 1000:
                relocation_recommendations.append({
                    'source_branch': branch_name,
                    'target_branch': branch_info['nearest'][0]['branch'],
                    'distance': nearest_distance,
                    'recommendation': 'Consider merger - Very close proximity',
                    'priority': 'High'
                })
            # If within 1.5km, monitor
            elif nearest_distance < 1500:
                relocation_recommendations.append({
                    'source_branch': branch_name,
                    'target_branch': branch_info['nearest'][0]['branch'],
                    'distance': nearest_distance,
                    'recommendation': 'Monitor for potential optimization',
                    'priority': 'Medium'
                })
    
    # Sort by distance (closest first)
    relocation_recommendations.sort(key=lambda x: x['distance'])
    return relocation_recommendations

# Routes
@app.route('/')
def index():
    """Main dashboard page"""
    if not load_data():
        return "Error: Could not load branch data. Please check cabang.csv file."
    
    return render_template('index.html', branches=data['nama_cabang'].tolist())

@app.route('/api/overview-map')
def overview_map():
    """API endpoint for overview map"""
    map_html = create_overview_map()
    branch_distances = calculate_nearest_branches()
    relocation_analysis = analyze_branch_relocation()
    
    return jsonify({
        'map_html': map_html,
        'branch_distances': branch_distances,
        'relocation_analysis': relocation_analysis
    })

@app.route('/api/branch-detail/<branch_name>')
def branch_detail(branch_name):
    """API endpoint for branch detail map"""
    map_html, poi_stats = create_branch_detail_map(branch_name)
    
    return jsonify({
        'map_html': map_html,
        'poi_stats': poi_stats,
        'branch_name': branch_name
    })

@app.route('/api/poi-details/<branch_name>/<category>')
def poi_details(branch_name, category):
    """API endpoint for specific POI category details"""
    if data is None:
        load_data()  # Ensure data is loaded
    
    branch_data = data[data['nama_cabang'] == branch_name]
    if branch_data.empty:
        return jsonify({'error': 'Branch not found'}), 404
    
    branch = branch_data.iloc[0]
    poi_list = get_poi_data(branch['latitude'], branch['longitude'])
    
    # Filter POIs by category
    filtered_pois = []
    
    for poi in poi_list:
        match = False
        
        if category == 'total_poi':
            match = True
        elif category == 'banks' and poi.get('is_bank', False):
            match = True
        elif category == 'shopping' and poi.get('category') in ['shop', 'supermarket', 'mall', 'store', 'retail']:
            match = True
        elif category == 'business_office' and poi.get('category') in ['office', 'company', 'government', 'financial', 'insurance']:
            match = True
        elif category == 'healthcare' and poi.get('category') in ['hospital', 'pharmacy', 'clinic', 'doctors']:
            match = True
        elif category == 'education' and poi.get('category') in ['school', 'university', 'library']:
            match = True
        elif category == 'transportation' and poi.get('category') in ['bus_stop', 'station', 'railway', 'public_transport']:
            match = True
        
        if match:
            filtered_pois.append(poi)
    
    # Sort by distance
    filtered_pois.sort(key=lambda x: x['distance'])
    
    return jsonify({
        'category': category,
        'branch_name': branch_name,
        'pois': filtered_pois,
        'total_pois': len(filtered_pois)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)