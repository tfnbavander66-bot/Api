from flask import Flask, request, Response, jsonify
import requests
import json
import re
import gzip
import brotli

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

def decompress_response(response):
    """Handle compressed responses properly"""
    content_encoding = response.headers.get('Content-Encoding', '').lower()
    content = response.content
    
    if content_encoding == 'gzip':
        try:
            content = gzip.decompress(content)
        except:
            pass
    elif content_encoding == 'br':
        try:
            content = brotli.decompress(content)
        except:
            pass
    
    return content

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
                  if key.lower() not in ['host', 'content-length', 'accept-encoding']}
        
        # Forward request body
        data = request.get_data()
        
        # Forward request to original API
        response = requests.request(
            method=request.method,
            url=target_url,
            params=params,
            headers=headers,
            data=data,
            timeout=30,
            stream=True  # Stream response to handle binary data
        )
        
        # Get raw content
        raw_content = response.content
        
        # Try to decode as text if possible
        text_content = None
        content_type = response.headers.get('content-type', '')
        
        # Try different encodings
        if 'application/json' in content_type or 'text/' in content_type:
            for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    text_content = raw_content.decode(encoding)
                    break
                except:
                    continue
        
        if text_content:
            # Process text content
            if 'application/json' in content_type:
                try:
                    original_data = json.loads(text_content)
                    modified_data = replace_dev_name(original_data)
                    return jsonify(modified_data), response.status_code
                except:
                    pass
            
            # Process as plain text
            modified_text = replace_dev_name(text_content)
            return Response(
                modified_text, 
                status=response.status_code, 
                content_type=content_type
            )
        else:
            # Return binary data as-is
            return Response(
                raw_content,
                status=response.status_code,
                content_type=content_type or 'application/octet-stream'
            )
            
    except requests.exceptions.Timeout:
        return jsonify({
            'success': False,
            'message': 'Request timeout',
            'api_dev': '@bigbullcheat'
        }), 504
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Proxy error: {str(e)}',
            'api_dev': '@bigbullcheat'
        }), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'active',
        'message': 'API is running - @bigbullcheat',
        'api_dev': '@bigbullcheat'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
