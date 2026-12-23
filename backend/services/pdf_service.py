from PIL import Image
import io

def create_pdf(image_bytes_list):
    images = []
    for img_bytes in image_bytes_list:
        img = Image.open(io.BytesIO(img_bytes))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        images.append(img)
        
    pdf_bytes = io.BytesIO()
    if images:
        images[0].save(pdf_bytes, format='PDF', save_all=True, append_images=images[1:])
    return pdf_bytes.getvalue()