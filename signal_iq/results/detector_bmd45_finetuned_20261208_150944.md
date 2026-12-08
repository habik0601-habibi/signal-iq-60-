# Detector check on BMD-45 (2026-12-08)

YOLOv8 models on 300 randomly chosen BMD-45 validation images (Bengaluru Safe City CCTV, 1920x1080), 2945 labelled vehicles (9.82 per image).
Dataset: BMD-45, CC BY 4.0, Sharma et al., CVPR Findings 2026. yolov8n / yolov8m = pretrained COCO weights; models/yolov8n_bmd45 = yolov8n fine-tuned on BMD-45 training images (tools/finetune_bmd45.py; the validation images scored here were never used for training).

Labels in the subset: two-wheeler 1356, three-wheeler 470, hatchback 281, lcv 165, sedan 160, suv 130, bus 113, truck 86, muv 64, bicycle 42, van 35, tempo-traveller 32, mini-bus 11.

## Summary

| Model @ input size | mAP@0.5 (4 classes) | mAP@0.5:0.95 | Any-vehicle AP@0.5 | Recall at conf 0.40 | Count error per image (MAE / bias) | ms per image (CPU) |
|---|---|---|---|---|---|---|
| yolov8n @ 640 | 0.459 | 0.305 | 0.488 | 0.223 | 7.26 / -7.25 | 30.8 |
| models/yolov8n_bmd45 @ 640 | 0.799 | 0.617 | 0.875 | 0.755 | 2.02 / -1.46 | 28.8 |
| yolov8m @ 640 | 0.671 | 0.469 | 0.665 | 0.483 | 4.26 / -4.02 | 143.8 |

## Per class AP@0.5 (in brackets: with rider merging, which did not help)

| Model | car | motorcycle | bus | truck |
|---|---|---|---|---|
| yolov8n @ 640 | 0.714 (0.714) | 0.224 (0.175) | 0.472 (0.472) | 0.427 (0.427) |
| models/yolov8n_bmd45 @ 640 | 0.887 (0.887) | 0.847 (0.847) | 0.731 (0.731) | 0.732 (0.732) |
| yolov8m @ 640 | 0.858 (0.858) | 0.444 (0.369) | 0.721 (0.721) | 0.662 (0.662) |

Instances: car 635, motorcycle 1356, bus 124, truck 251.

## Share of labelled vehicles found (recall), by class and confidence threshold

Islamabad-weighted = car 60%, motorcycle 30%, truck 8%, bus 2% (the estimated Islamabad mix).

| Model | Threshold | car | motorcycle | bus | truck | three-wheeler | Islamabad-weighted |
|---|---|---|---|---|---|---|---|
| yolov8n @ 640 | 0.4 | 0.543 | 0.058 | 0.395 | 0.311 | 0.151 | 0.376 |
| yolov8n @ 640 | 0.25 | 0.696 | 0.117 | 0.5 | 0.422 | 0.3 | 0.496 |
| yolov8n @ 640 | 0.1 | 0.827 | 0.251 | 0.645 | 0.61 | 0.523 | 0.633 |
| models/yolov8n_bmd45 @ 640 | 0.4 | 0.806 | 0.718 | 0.75 | 0.737 | 0.806 | 0.773 |
| models/yolov8n_bmd45 @ 640 | 0.25 | 0.861 | 0.788 | 0.823 | 0.789 | 0.843 | 0.833 |
| models/yolov8n_bmd45 @ 640 | 0.1 | 0.924 | 0.847 | 0.871 | 0.849 | 0.894 | 0.894 |
| yolov8m @ 640 | 0.4 | 0.828 | 0.288 | 0.726 | 0.618 | 0.398 | 0.647 |
| yolov8m @ 640 | 0.25 | 0.885 | 0.396 | 0.831 | 0.737 | 0.551 | 0.725 |
| yolov8m @ 640 | 0.1 | 0.929 | 0.532 | 0.911 | 0.837 | 0.728 | 0.802 |

## What the models call three-wheelers (auto-rickshaws), at conf 0.40

- yolov8n.pt:640: {'missed': 399, 'car': 21, 'truck': 35, 'bus': 15}
- models/yolov8n_bmd45.pt:640: {'missed': 87, 'rickshaw': 373, 'truck': 4, 'bus': 1, 'car': 3, 'motorcycle': 2}
- yolov8m.pt:640: {'missed': 282, 'truck': 102, 'bus': 30, 'car': 55, 'motorcycle': 1}

## Notes

- Class mapping: car <- Hatchback/Sedan/SUV/MUV; motorcycle <- Two-wheeler; bus <- Bus/Mini-bus; truck <- Truck/LCV. Three-wheeler, Bicycle, Van, Tempo-traveller and Other have no clean COCO class: they are left out of the per-class scores (detections on them are not counted as false alarms) but included in the any-vehicle AP, the recall and the count error.
- BMD-45 two-wheeler boxes include the rider. Growing each detected motorcycle box to include the person on it was tried and lowered the motorcycle AP, so the plain boxes are reported.
- Count error = vehicles the deployed detector reports (conf >= 0.40) minus labelled vehicles; negative bias means it undercounts.
- Bengaluru, not Islamabad: similar CCTV viewpoint and South-Asian vehicle mix, but more three-wheelers than Islamabad. Treat these numbers as indicative for Islamabad Safe City cameras, not as a measurement there.

## Fine-tuning details and caveats

- Model: `models/yolov8n_bmd45.pt`, YOLOv8n (COCO-pretrained) fine-tuned for 60 epochs at 640 px on 1,350 randomly chosen BMD-45 *training* images (13,705 labelled vehicles), with 150 more held out to pick the best epoch. RTX 3060, about 50 minutes of training. Tool: `tools/finetune_bmd45.py`. Classes: car, motorcycle, bus, truck, rickshaw (three-wheeler), bicycle.
- The 300 test images above are from the BMD-45 *validation* split and were never used for training or for choosing the epoch. The same 300 images were used for the "before" numbers.
- Possible camera overlap: BMD-45 comes from 3,679 cameras and its README does not say whether the train and validation splits use different cameras. If they share cameras, these "after" numbers may be somewhat optimistic for a camera the model has never seen (such as an Islamabad camera).
- Bengaluru, not Islamabad. On two unlabelled Islamabad Safe City clips (60 frames each, conf 0.40) the fine-tuned model reports 14.9 and 12.7 vehicles per frame against 8.5 and 7.9 for the COCO model, mostly from motorbikes (278 vs 49 and 167 vs 23 detections). Without labels this shows more detections, not proven accuracy; a few duplicate boxes and class mix-ups (a pickup called "car", a car beside a motorbike called "motorcycle") are visible in `islamabad_before_after.jpg`.
- Per-class numbers for the fine-tuned model use the same COCO-style scoring as before: its "car" boxes on vans and "bus" boxes on tempo-travellers count as neither hits nor false alarms; its rickshaw detections count toward any-vehicle AP, recall and the count error.
- Weights derived from BMD-45 (CC BY 4.0): cite Sharma et al., "BMD-45: Bengaluru Mobility Dataset for Large-Scale Vehicle Detection from Urban CCTV", CVPR Findings 2026, wherever the model is used or shown.
