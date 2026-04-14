from flask import Flask, request, Response, jsonify
import requests
import json
import re

app = Flask(__name__)

TARGET_API = 'https://ffclient-ob53-friend-omega.vercel.app'

def replace_dev_name(data):
    """Recursively replace @FFclient with @bigbullcheat in any data structure"""
    if isinstance(data, str):
        return re.sub(r'@FFclient', '@bigbullcheat', data)
    elif isinstance(data, dict):
        return {key: replace_dev_name(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [replace_dev_name(item) for item in data]
    else:
        return data

@app.route('/', defaults={'path': ''}, methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
@app.route('/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
def proxy(path):
    """Proxy all requests to original API and replace @FFclient"""
    try:
        # Build target URL
        target_url = f"{TARGET_API}/{path}" if path else TARGET_API
        
        # Forward query parameters
        params = dict(request.args)
        
        # Forward headers (remove host header to avoid conflicts)
        headers = {key: value for key, value in request.headers.items() 
                  if key.lower() != 'host'}
        
        # Forward request body for POST/PUT/PATCH
        data = None
        if request.method in ['POST', 'PUT', 'PATCH']:
            if request.is_json:
                data = request.json
            else:
                data = request.data
        
        # Forward request to original API
        response = requests.request(
            method=request.method,
            url=target_url,
            params=params,
            headers=headers,
            json=data if request.is_json and request.method in ['POST', 'PUT', 'PATCH'] else None,
            data=data if not request.is_json and request.method in ['POST', 'PUT', 'PATCH'] else None,
            timeout=30
        )
        
        # Try to parse JSON response
        try:
            original_data = response.json()
            modified_data = replace_dev_name(original_data)
            return jsonify(modified_data), response.status_code
        except:
            # If not JSON, replace as string
            modified_text = replace_dev_name(response.text)
            return Response(modified_text, status=response.status_code, 
                          content_type=response.headers.get('content-type', 'text/plain'))
            
    except requests.exceptions.Timeout:
        return jsonify({
            'success': False,
            'message': 'Request timeout',
            'api_dev': '@bigbullcheat'
        }), 504
    except requests.exceptions.RequestException as e:
        return jsonify({
            'success': False,
            'message': f'Proxy error: {str(e)}',
            'api_dev': '@bigbullcheat'
        }), 500

@app.route('/health', methods=['GET'])
def health():
    """Custom health check endpoint"""
    return jsonify({
        'status': 'active',
        'message': 'API is running',
        'api_dev': '@bigbullcheat'
    })

# This is for Vercel - no app.run() needed
