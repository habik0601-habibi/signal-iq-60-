from ultralytics import YOLO

model = YOLO('yolov8n.pt')
print('YOLO loaded successfully')
print('Model type:', type(model))