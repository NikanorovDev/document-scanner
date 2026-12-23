import cv2
import numpy as np


def order_points(pts):
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def auto_canny(image, sigma=0.33):
    v = np.median(image)
    lower = int(max(0, (1.0 - sigma) * v))
    upper = int(min(255, (1.0 + sigma) * v))
    return cv2.Canny(image, lower, upper)


def detect_document(image_bytes):
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None:
        raise ValueError("Не удалось прочитать изображение")

    if img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    h, w = img.shape[:2]
    image_area = h * w
    

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = auto_canny(blurred, sigma=0.33)
    
    kernel = np.ones((3, 3), np.uint8)
    edged = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    contours, _ = cv2.findContours(edged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    
    for c in contours[:10]:
        area = cv2.contourArea(c)
        if area < image_area * 0.1:
            continue
        
        hull = cv2.convexHull(c)
        hull_area = cv2.contourArea(hull)
        if hull_area == 0:
            continue
        solidity = area / hull_area
        if solidity < 0.8:
            continue
        
        for epsilon_factor in [0.02, 0.03, 0.04, 0.05]:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, epsilon_factor * peri, True)
            
            if len(approx) == 4:
                pts = approx.reshape(4, 2)
                sides = []
                for i in range(4):
                    p1 = pts[i]
                    p2 = pts[(i + 1) % 4]
                    sides.append(np.linalg.norm(p2 - p1))
                
                min_side = min(sides)
                if min_side > min(h, w) * 0.1:
                    return pts.tolist()
    

    adaptive = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY_INV, 11, 2
    )
    
    kernel = np.ones((5, 5), np.uint8)
    adaptive = cv2.morphologyEx(adaptive, cv2.MORPH_CLOSE, kernel, iterations=2)
    adaptive = cv2.morphologyEx(adaptive, cv2.MORPH_OPEN, kernel, iterations=1)
    
    contours, _ = cv2.findContours(adaptive, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    
    for c in contours[:10]:
        area = cv2.contourArea(c)
        if area < image_area * 0.1:
            continue
        
        for epsilon_factor in [0.02, 0.03, 0.04]:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, epsilon_factor * peri, True)
            
            if len(approx) == 4:
                pts = approx.reshape(4, 2)
                sides = []
                for i in range(4):
                    p1 = pts[i]
                    p2 = pts[(i + 1) % 4]
                    sides.append(np.linalg.norm(p2 - p1))
                
                min_side = min(sides)
                if min_side > min(h, w) * 0.1:
                    return pts.tolist()
    

    margin = int(min(h, w) * 0.05)
    return np.array([
        [margin, margin],
        [w - margin, margin],
        [w - margin, h - margin],
        [margin, h - margin]
    ], dtype=np.float32).tolist()


def scan_document(image_bytes, points, mode):
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    pts = np.array(points, dtype="float32")
    rect = order_points(pts)
    (tl, tr, br, bl) = rect

    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))

    heightA = np.sqrt(((tr[1] - br[1]) ** 2) + ((tr[0] - br[0]) ** 2))
    heightB = np.sqrt(((tl[1] - bl[1]) ** 2) + ((tl[0] - bl[0]) ** 2))
    maxHeight = max(int(heightA), int(heightB))

    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]
    ], dtype="float32")

    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(img, M, (maxWidth, maxHeight), flags=cv2.INTER_LINEAR)

    if mode == 'bw':
        gray = cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        warped = cv2.adaptiveThreshold(
            gray, 255, 
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 
            15, 10
        )
        kernel = np.ones((2, 2), np.uint8)
        warped = cv2.morphologyEx(warped, cv2.MORPH_OPEN, kernel, iterations=1)
        
    elif mode == 'enhanced':
        lab = cv2.cvtColor(warped, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        limg = cv2.merge((cl, a, b))
        warped = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
        
        gaussian = cv2.GaussianBlur(warped, (0, 0), 3)
        warped = cv2.addWeighted(warped, 1.5, gaussian, -0.5, 0)
        
        hsv = cv2.cvtColor(warped, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        s = cv2.add(s, 20)
        s = np.clip(s, 0, 255)
        hsv = cv2.merge((h, s, v))
        warped = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    _, buffer = cv2.imencode('.png', warped)
    return buffer.tobytes()