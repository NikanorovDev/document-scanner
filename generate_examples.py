
import cv2
import numpy as np
import os

os.makedirs('examples', exist_ok=True)

def create_doc_image(filename, text="DOCUMENT", angle=15):
    img = np.ones((800, 600, 3), dtype=np.uint8) * 240 
    

    pts = np.array([[150, 150], [450, 120], [480, 650], [120, 680]], np.int32)
    cv2.polylines(img, [pts], True, (0,0,0), 2)
    cv2.fillPoly(img, [pts], (255,255,255))
    

    for i in range(10):
        y = 200 + i * 40
        cv2.line(img, (180, y), (420, y), (50, 50, 50), 2)
        
    cv2.putText(img, text, (200, 180), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,0), 2)
    

    h, w = img.shape[:2]
    pts1 = np.float32([[0,0], [w,0], [0,h], [w,h]])
    pts2 = np.float32([[50,50], [w-50,20], [20,h-50], [w-20,h-20]])
    M = cv2.getPerspectiveTransform(pts1, pts2)
    img = cv2.warpPerspective(img, M, (w, h))
    
    cv2.imwrite(f'examples/{filename}', img)

create_doc_image('doc1_photo.jpg', 'INVOICE')
create_doc_image('doc2_photo.jpg', 'CONTRACT')
print("Примеры созданы в папке /examples")