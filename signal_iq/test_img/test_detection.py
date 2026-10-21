from ultralytics import YOLO
import cv2
import os

model = YOLO('yolov8m.pt')

images = [
    'test_img/test4.jpg',
    'test_img/test5.jpg',
    'test_img/test6.jpg',
]

# Output folder = root signal_iq folder (where yolov8m.pt is)
output_dir = '.'

for img_path in images:
    results = model(
        img_path,
        conf=0.25,
        iou=0.45,
        imgsz=1280,
        classes=[2, 3, 5, 7]  # vehicles only
    )
    
    print(f'\n--- {img_path} ---')
    for r in results:
        print(f'Total vehicles detected: {len(r.boxes)}')
        for box in r.boxes:
            cls = r.names[int(box.cls)]
            conf = float(box.conf)
            print(f'  {cls} | {conf:.2f}')
    
    # Save to root folder
    filename = os.path.basename(img_path).replace('.jpg', '_output.jpg')
    output_path = os.path.join(output_dir, filename)
    annotated = results[0].plot()
    cv2.imwrite(output_path, annotated)
    print(f'Saved: {output_path}')