import os
import sys
import base64
import logging
import time
import uuid
from datetime import datetime
from io import BytesIO
from flask import Flask, request, jsonify
from flask_cors import CORS
from mistralai import Mistral
from dotenv import load_dotenv
import requests
from werkzeug.utils import secure_filename
import json
from gemini_service import get_gemini_service

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for all domains

# Configuration
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
FLASK_PORT = int(os.getenv("FLASK_PORT", 5000))
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "temp_uploads")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 16 * 1024 * 1024))  # 16MB default
AI_ANALYSIS_ENABLED = os.getenv("AI_ANALYSIS_ENABLED", "true").lower() == "true"

# Ensure required directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("logs", exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/flask_ocr_ai.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Validate API keys
if not MISTRAL_API_KEY:
    logger.error("MISTRAL_API_KEY environment variable not set")
    sys.exit(1)

# Initialize Mistral client
client = Mistral(api_key=MISTRAL_API_KEY)

# Initialize Gemini AI service
try:
    gemini_service = get_gemini_service() if AI_ANALYSIS_ENABLED else None
    if gemini_service:
        logger.info("Gemini AI service initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Gemini AI service: {e}")
    gemini_service = None
    AI_ANALYSIS_ENABLED = False

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def encode_pdf_bytes(pdf_bytes):
    """Encode PDF bytes to base64 string."""
    try:
        return base64.b64encode(pdf_bytes).decode('utf-8')
    except Exception as e:
        logger.error(f"Failed to encode PDF bytes: {e}")
        raise

def extract_text_from_pdf(pdf_bytes, include_images=False):
    """Extract text from PDF using Mistral OCR."""
    try:
        # Encode PDF to base64
        b64_data = encode_pdf_bytes(pdf_bytes)
        
        # Call Mistral OCR API
        response = client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{b64_data}"
            },
            include_image_base64=include_images
        )
        
        # Extract text from all pages
        extracted_text = ""
        pages_data = []
        
        for page in response.pages:
            page_data = {
                "page_number": page.index + 1,
                "markdown": page.markdown
            }
            if include_images and hasattr(page, 'image_base64') and page.image_base64:
                page_data["image_base64"] = page.image_base64
            
            pages_data.append(page_data)
            extracted_text += f"Page {page.index + 1}:\n{page.markdown}\n\n"
        
        return {
            "success": True,
            "extracted_text": extracted_text.strip(),
            "pages": pages_data,
            "total_pages": len(pages_data)
        }
        
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise

def process_pdf_with_ai_analysis(pdf_bytes, include_images=False, filename=None):
    """Process PDF with OCR and AI analysis."""
    start_time = time.time()
    run_id = f"ocr-analysis-{int(time.time())}-{uuid.uuid4().hex[:8]}"
    
    logger.info(f"Starting PDF processing with AI analysis. Run ID: {run_id}")
    
    try:
        # Step 1: Extract text using OCR
        logger.info(f"Extracting text from PDF ({len(pdf_bytes)} bytes)")
        ocr_start = time.time()
        
        ocr_result = extract_text_from_pdf(pdf_bytes, include_images)
        ocr_time = time.time() - ocr_start
        
        logger.info(f"OCR completed in {ocr_time:.2f}s. Extracted {len(ocr_result['extracted_text'])} characters")
        
        # Step 2: Analyze text with AI (if enabled)
        analysis_result = None
        ai_time = 0
        
        if AI_ANALYSIS_ENABLED and gemini_service and ocr_result['extracted_text']:
            logger.info("Starting AI analysis of extracted text")
            ai_start = time.time()
            
            try:
                analysis_result = gemini_service.analyze_text(
                    ocr_result['extracted_text'], 
                    run_id
                )
                ai_time = time.time() - ai_start
                logger.info(f"AI analysis completed in {ai_time:.2f}s")
                
            except Exception as e:
                logger.error(f"AI analysis failed: {e}")
                ai_time = time.time() - ai_start
        
        total_time = time.time() - start_time
        
        # Format response to match Excel processor structure
        response_data = {
            "success": True,
            "filename": filename or f"processed_{run_id}.pdf",
            "file_size": len(pdf_bytes),
            "processed_at": datetime.now().isoformat(),
            "results": {
                "extracted_text": ocr_result['extracted_text'],
                "confidence": 0.95,  # Default confidence for Mistral OCR
                "processing_time": f"{total_time:.2f}s",
                "ocr_time": f"{ocr_time:.2f}s",
                "ai_time": f"{ai_time:.2f}s" if ai_time > 0 else "0s",
                "total_pages": ocr_result['total_pages'],
                "pages": ocr_result['pages']
            },
            "run_id": run_id
        }
        
        # Add AI analysis results if available
        if analysis_result and analysis_result.get('success'):
            response_data.update({
                "metrics": analysis_result['metrics'],
                "meta": analysis_result['meta'],
                "rows": analysis_result['rows']
            })
            logger.info(f"AI analysis results: Revenue={analysis_result['metrics']['total_revenue']}, Deals={analysis_result['metrics']['deals_won']}, AOV={analysis_result['metrics']['aov']}")
        else:
            # Default metrics if AI analysis not available
            response_data.update({
                "metrics": {
                    "total_revenue": 0,
                    "deals_won": 0,
                    "aov": 0
                },
                "meta": {
                    "insights": [
                        f"Successfully extracted text from {ocr_result['total_pages']} page(s)",
                        "AI analysis not available - check configuration",
                        "OCR processing completed successfully"
                    ]
                },
                "rows": len(ocr_result['extracted_text'].split('\n')) if ocr_result['extracted_text'] else 0
            })
        
        logger.info(f"PDF processing completed successfully. Run ID: {run_id}, Total time: {total_time:.2f}s")
        return response_data
        
    except Exception as e:
        logger.error(f"Error processing PDF: {e}")
        return {
            "success": False,
            "error": str(e),
            "run_id": run_id,
            "timestamp": datetime.now().isoformat()
        }

def download_file_from_url(url):
    """Download file from URL and return bytes."""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        # Check content type
        content_type = response.headers.get('content-type', '')
        if 'pdf' not in content_type.lower():
            if not url.lower().endswith('.pdf'):
                logger.warning(f"URL may not be a PDF file: {url}")
        
        return response.content
    except Exception as e:
        logger.error(f"Failed to download file from URL {url}: {e}")
        raise

@app.route('/health', methods=['GET'])
def health_check():
    """Enhanced health check endpoint."""
    ocr_status = "healthy"
    ai_status = "disabled"
    
    # Test OCR service
    try:
        # Simple test to ensure Mistral client is working
        test_response = client._client.get("/v1/models")  # Simple API call
        ocr_status = "healthy"
    except:
        ocr_status = "unhealthy"
    
    # Test AI service
    if AI_ANALYSIS_ENABLED and gemini_service:
        try:
            ai_health = gemini_service.health_check()
            ai_status = ai_health.get('status', 'unknown')
        except:
            ai_status = "unhealthy"
    
    return jsonify({
        "status": "healthy" if ocr_status == "healthy" else "degraded",
        "service": "Enhanced Mistral OCR + AI Analysis Service",
        "version": "2.0.0",
        "timestamp": time.time(),
        "components": {
            "ocr_service": ocr_status,
            "ai_analysis": ai_status,
            "ai_enabled": AI_ANALYSIS_ENABLED
        },
        "features": [
            "PDF OCR extraction",
            "Business metrics analysis",
            "Financial data extraction",
            "AI-powered insights"
        ]
    })

@app.route('/ocr/process', methods=['POST'])
def process_ocr():
    """Enhanced OCR processing with AI analysis."""
    try:
        # Handle file upload
        if 'file' in request.files:
            file = request.files['file']
            
            if file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            if not allowed_file(file.filename):
                return jsonify({"error": "File type not allowed. Only PDF files are supported."}), 400
            
            pdf_bytes = file.read()
            filename = secure_filename(file.filename)
            
        # Handle JSON data (base64 or direct data)
        elif request.is_json:
            data = request.get_json()
            
            if 'base64_data' in data:
                try:
                    base64_str = data['base64_data']
                    if base64_str.startswith('data:'):
                        base64_str = base64_str.split(',', 1)[1]
                    
                    pdf_bytes = base64.b64decode(base64_str)
                    filename = data.get('filename', f'uploaded_{uuid.uuid4().hex}.pdf')
                    
                except Exception as e:
                    return jsonify({"error": f"Invalid base64 data: {str(e)}"}), 400
                    
            elif 'file_data' in data:
                pdf_bytes = data['file_data'].encode() if isinstance(data['file_data'], str) else data['file_data']
                filename = data.get('filename', f'uploaded_{uuid.uuid4().hex}.pdf')
                
            else:
                return jsonify({"error": "No file data provided. Use 'file' upload or 'base64_data' in JSON."}), 400
        else:
            return jsonify({"error": "No file data provided"}), 400
        
        # Check file size
        if len(pdf_bytes) > MAX_FILE_SIZE:
            return jsonify({"error": f"File too large. Maximum size is {MAX_FILE_SIZE} bytes."}), 400
        
        # Get options from request
        include_images = False
        if request.form:
            include_images = request.form.get('include_images', 'false').lower() == 'true'
        elif request.is_json:
            include_images = request.get_json().get('include_images', False)
        
        logger.info(f"Processing PDF: {filename} ({len(pdf_bytes)} bytes)")
        
        # Process PDF with AI analysis
        result = process_pdf_with_ai_analysis(pdf_bytes, include_images, filename)
        
        if result['success']:
            logger.info(f"Successfully processed {filename}")
            return jsonify(result)
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"Error in process_ocr: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/ocr/process-url', methods=['POST'])
def process_ocr_url():
    """Process PDF file from URL with AI analysis."""
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
        
        data = request.get_json()
        url = data.get('url')
        
        if not url:
            return jsonify({"error": "URL is required"}), 400
        
        include_images = data.get('include_images', False)
        
        logger.info(f"Processing PDF from URL: {url}")
        
        # Download file from URL
        pdf_bytes = download_file_from_url(url)
        
        # Check file size
        if len(pdf_bytes) > MAX_FILE_SIZE:
            return jsonify({"error": f"File too large. Maximum size is {MAX_FILE_SIZE} bytes."}), 400
        
        # Extract filename from URL
        filename = url.split('/')[-1] if '/' in url else f'url_download_{uuid.uuid4().hex}.pdf'
        
        # Process PDF with AI analysis
        result = process_pdf_with_ai_analysis(pdf_bytes, include_images, filename)
        result['source_url'] = url
        
        if result['success']:
            logger.info(f"Successfully processed PDF from URL: {url}")
            return jsonify(result)
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"Error in process_ocr_url: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/ocr/analyze-text', methods=['POST'])
def analyze_text():
    """Analyze already extracted text with AI."""
    try:
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
        
        data = request.get_json()
        text = data.get('text', '')
        run_id = data.get('run_id')
        
        if not text or not text.strip():
            return jsonify({"error": "No text provided for analysis"}), 400
        
        if not AI_ANALYSIS_ENABLED or not gemini_service:
            return jsonify({"error": "AI analysis is not enabled or available"}), 503
        
        logger.info(f"Analyzing text ({len(text)} characters)")
        
        # Analyze with AI
        result = gemini_service.analyze_text(text, run_id)
        
        if result.get('success'):
            # Format response to match expected structure
            response_data = {
                "success": True,
                "text_length": len(text),
                "processed_at": datetime.now().isoformat(),
                "results": {
                    "extracted_text": text[:1000] + "..." if len(text) > 1000 else text,
                    "confidence": result['meta'].get('confidence_score', 0.8),
                    "processing_time": result['processing_time']
                },
                "metrics": result['metrics'],
                "meta": result['meta'],
                "rows": result['rows'],
                "run_id": result['run_id']
            }
            
            logger.info(f"Text analysis completed successfully")
            return jsonify(response_data)
        else:
            return jsonify(result), 500
        
    except Exception as e:
        logger.error(f"Error in analyze_text: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }), 500

@app.route('/debug/request', methods=['POST'])
def debug_request():
    """Debug endpoint to inspect incoming requests."""
    try:
        debug_info = {
            "method": request.method,
            "headers": dict(request.headers),
            "content_type": request.content_type,
            "is_json": request.is_json,
            "form_data": dict(request.form) if request.form else None,
            "json_data": request.get_json() if request.is_json else None,
            "files": list(request.files.keys()) if request.files else None,
            "raw_data_length": len(request.data) if request.data else 0,
            "args": dict(request.args) if request.args else None
        }
        
        logger.info(f"Debug request info: {debug_info}")
        return jsonify({
            "success": True,
            "message": "Request debug information captured",
            "debug_info": debug_info,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in debug endpoint: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/ocr/batch-status', methods=['GET'])
def batch_status():
    """Get status of batch processing (from existing CSV file)."""
    try:
        status_file = "processed_files.csv"
        if not os.path.exists(status_file):
            return jsonify({
                "success": True,
                "total_files": 0,
                "processed_files": [],
                "message": "No batch processing history found"
            })
        
        import csv
        processed_files = []
        
        with open(status_file, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                processed_files.append({
                    "filename": row['filename'],
                    "status": row['status'],
                    "attempts": int(row.get('attempts', 0)),
                    "error": row.get('error', '')
                })
        
        return jsonify({
            "success": True,
            "total_files": len(processed_files),
            "processed_files": processed_files
        })
        
    except Exception as e:
        logger.error(f"Error in batch_status: {e}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    logger.info(f"Starting Enhanced Flask OCR + AI Service on port {FLASK_PORT}")
    logger.info(f"Debug mode: {FLASK_DEBUG}")
    logger.info(f"Upload folder: {UPLOAD_FOLDER}")
    logger.info(f"Max file size: {MAX_FILE_SIZE} bytes")
    logger.info(f"AI Analysis enabled: {AI_ANALYSIS_ENABLED}")
    
    if AI_ANALYSIS_ENABLED and gemini_service:
        logger.info("✅ Gemini AI service ready for business analysis")
    else:
        logger.warning("⚠️ AI analysis disabled - check Gemini configuration")
    
    app.run(
        host='0.0.0.0',
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        threaded=True
    )