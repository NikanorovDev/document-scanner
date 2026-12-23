import os
import json
import io
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from services import cv_service, pdf_service

app = Flask(__name__)
CORS(app)  

app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

ALLOWED_IMG_EXT = {'png', 'jpg', 'jpeg'}
MAX_IMG_SIZE = 10 * 1024 * 1024

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMG_EXT

def validate_image(file_storage):
    if not file_storage or file_storage.filename == '':
        return None, "Файл не выбран"
    if not allowed_file(file_storage.filename):
        return None, "Неверный формат. Разрешены только PNG, JPG, JPEG"
    file_bytes = file_storage.read()
    if len(file_bytes) > MAX_IMG_SIZE:
        return None, "Размер изображения превышает 10 МБ"
    return file_bytes, None

@app.route('/api/detect', methods=['POST'])
def detect():
    file = request.files.get('image')
    img_bytes, err = validate_image(file)
    if err:
        return jsonify({"error": err}), 400
    try:
        points = cv_service.detect_document(img_bytes)
        return jsonify({"points": points})
    except Exception as e:
        return jsonify({"error": f"Ошибка обработки: {str(e)}"}), 500

@app.route('/api/scan', methods=['POST'])
def scan():
    file = request.files.get('image')
    img_bytes, err = validate_image(file)
    if err:
        return jsonify({"error": err}), 400
    points = request.form.get('points')
    mode = request.form.get('mode', 'color')
    if not points:
        return jsonify({"error": "Не переданы координаты углов"}), 400
    try:
        pts = json.loads(points)
        if len(pts) != 4:
            raise ValueError
    except:
        return jsonify({"error": "Неверный формат координат"}), 400
    try:
        result_bytes = cv_service.scan_document(img_bytes, pts, mode)
        return send_file(
            io.BytesIO(result_bytes),
            mimetype='image/png',
            as_attachment=True,
            download_name='scanned_document.png'
        )
    except Exception as e:
        return jsonify({"error": f"Ошибка сканирования: {str(e)}"}), 500

@app.route('/api/batch_scan', methods=['POST'])
def batch_scan():
    files = request.files.getlist('images')
    mode = request.form.get('mode', 'color')
    if not files:
        return jsonify({"error": "Файлы не выбраны"}), 400
    
    processed_images = []
    for file in files:
        img_bytes, err = validate_image(file)
        if err:
            return jsonify({"error": f"Ошибка в файле {file.filename}: {err}"}), 400
        try:
            pts = cv_service.detect_document(img_bytes)
            res_bytes = cv_service.scan_document(img_bytes, pts, mode)
            processed_images.append(res_bytes)
        except Exception as e:
            return jsonify({"error": f"Ошибка обработки {file.filename}: {str(e)}"}), 500
    
    if not processed_images:
        return jsonify({"error": "Не удалось обработать файлы"}), 400
    
    try:
        pdf_bytes = pdf_service.create_pdf(processed_images)
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name='scanned_documents.pdf'
        )
    except Exception as e:
        return jsonify({"error": f"Ошибка создания PDF: {str(e)}"}), 500
    files = request.files.getlist('images')
    mode = request.form.get('mode', 'color')
    if not files:
        return jsonify({"error": "Файлы не выбраны"}), 400
    
    processed_images = []
    skipped_files = []
    
    for file in files:
        img_bytes, err = validate_image(file)
        if err:
            return jsonify({"error": f"Ошибка в файле {file.filename}: {err}"}), 400
        try:
            pts = cv_service.detect_document(img_bytes, debug=True)
            
            if pts is None:
                skipped_files.append(file.filename)
                continue
            
            res_bytes = cv_service.scan_document(img_bytes, pts, mode)
            processed_images.append(res_bytes)
        except Exception as e:
            return jsonify({"error": f"Ошибка обработки {file.filename}: {str(e)}"}), 500
    
    if not processed_images:
        return jsonify({"error": "Не удалось найти документы ни в одном файле"}), 400
    
    try:
        pdf_bytes = pdf_service.create_pdf(processed_images)
        response = send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name='scanned_documents.pdf'
        )
        

        if skipped_files:
            response.headers['X-Skipped-Files'] = ', '.join(skipped_files)
        
        return response
    except Exception as e:
        return jsonify({"error": f"Ошибка создания PDF: {str(e)}"}), 500
    
    files = request.files.getlist('images')
    mode = request.form.get('mode', 'color')
    if not files:
        return jsonify({"error": "Файлы не выбраны"}), 400
    processed_images = []
    for file in files:
        img_bytes, err = validate_image(file)
        if err:
            return jsonify({"error": f"Ошибка в файле {file.filename}: {err}"}), 400
        try:
            pts = cv_service.detect_document(img_bytes)
            res_bytes = cv_service.scan_document(img_bytes, pts, mode)
            processed_images.append(res_bytes)
        except Exception as e:
            return jsonify({"error": f"Ошибка обработки {file.filename}: {str(e)}"}), 500
    try:
        pdf_bytes = pdf_service.create_pdf(processed_images)
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=True,
            download_name='scanned_documents.pdf'
        )
    except Exception as e:
        return jsonify({"error": f"Ошибка создания PDF: {str(e)}"}), 500

@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({"error": "Превышен максимальный размер запроса (50 МБ)"}), 413

if __name__ == '__main__':
    app.run(debug=True, port=5000)