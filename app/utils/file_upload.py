import os
import uuid
from datetime import datetime
from flask import current_app
from werkzeug.utils import secure_filename
from PIL import Image

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

def generate_filename(original_filename):
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    unique_id = uuid.uuid4().hex[:8]
    new_filename = f"{timestamp}_{unique_id}.{ext}" if ext else f"{timestamp}_{unique_id}"
    return new_filename

def save_file(file, folder_type, allowed_extensions):
    if not file or file.filename == '':
        return None
    
    if not allowed_file(file.filename, allowed_extensions):
        return None
    
    original_filename = secure_filename(file.filename)
    new_filename = generate_filename(original_filename)
    
    base_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    
    date_folder = datetime.utcnow().strftime('%Y/%m/%d')
    upload_folder = os.path.join(base_folder, folder_type, date_folder)
    
    os.makedirs(upload_folder, exist_ok=True)
    
    file_path = os.path.join(upload_folder, new_filename)
    file.save(file_path)
    
    relative_path = os.path.join(folder_type, date_folder, new_filename).replace('\\', '/')
    
    return {
        'filename': new_filename,
        'original_filename': original_filename,
        'file_path': file_path,
        'relative_path': relative_path,
        'url': f'/uploads/{relative_path}'
    }

def save_image(file, folder_type='images', allowed_extensions=None):
    if allowed_extensions is None:
        allowed_extensions = current_app.config.get('ALLOWED_IMAGE_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})
    
    result = save_file(file, folder_type, allowed_extensions)
    if not result:
        return None
    
    try:
        with Image.open(result['file_path']) as img:
            result['width'] = img.width
            result['height'] = img.height
            result['format'] = img.format
    except Exception:
        pass
    
    return result

def save_video(file, folder_type='videos', allowed_extensions=None):
    if allowed_extensions is None:
        allowed_extensions = current_app.config.get('ALLOWED_VIDEO_EXTENSIONS', {'mp4', 'webm', 'mov', 'avi'})
    
    result = save_file(file, folder_type, allowed_extensions)
    if not result:
        return None
    
    return result

def generate_thumbnail(image_path, thumbnail_size=(300, 200)):
    try:
        with Image.open(image_path) as img:
            img.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)
            
            base, ext = os.path.splitext(image_path)
            thumbnail_path = f"{base}_thumb{ext}"
            
            img.save(thumbnail_path)
            
            return thumbnail_path
    except Exception as e:
        print(f"Error generating thumbnail: {e}")
        return None

def delete_file(file_path):
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
            return True
        except Exception as e:
            print(f"Error deleting file: {e}")
            return False
    return False
