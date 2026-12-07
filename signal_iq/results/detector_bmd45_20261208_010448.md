# Detector check on BMD-45 (2026-12-08)

Pretrained COCO YOLOv8 (no fine-tuning) on 300 randomly chosen BMD-45 validation images (Bengaluru Safe City CCTV, 1920x1080), 2945 labelled vehicles (9.82 per image).
Dataset: BMD-45, CC BY 4.0, Sharma et al., CVPR Findings 2026.

Labels in the subset: two-wheeler 1356, three-wheeler 470, hatchback 281, lcv 165, sedan 160, suv 130, bus 113, truck 86, muv 64, bicycle 42, van 35, tempo-traveller 32, mini-bus 11.

## Summary

| Model @ input size | mAP@0.5 (4 classes) | mAP@0.5:0.95 | Any-vehicle AP@0.5 | Recall at conf 0.40 | Count error per image (MAE / bias) | ms per image (CPU) |
|---|---|---|---|---|---|---|
| yolov8n @ 640 | 0.459 | 0.305 | 0.488 | 0.223 | 7.26 / -7.25 | 29.6 |
| yolov8m @ 640 | 0.671 | 0.469 | 0.665 | 0.483 | 4.26 / -4.02 | 142.1 |
| yolov8n @ 1280 | 0.533 | 0.354 | 0.574 | 0.337 | 5.95 / -5.84 | 89.6 |

## Per class AP@0.5 (in brackets: with rider merging, which did not help)

| Model | car | motorcycle | bus | truck |
|---|---|---|---|---|
| yolov8n @ 640 | 0.714 (0.714) | 0.224 (0.175) | 0.472 (0.472) | 0.427 (0.427) |
| yolov8m @ 640 | 0.858 (0.858) | 0.444 (0.369) | 0.721 (0.721) | 0.662 (0.662) |
| yolov8n @ 1280 | 0.791 (0.791) | 0.383 (0.325) | 0.475 (0.475) | 0.483 (0.483) |

Instances: car 635, motorcycle 1356, bus 124, truck 251.

## Share of labelled vehicles found (recall), by class and confidence threshold

Islamabad-weighted = car 60%, motorcycle 30%, truck 8%, bus 2% (the estimated Islamabad mix).

| Model | Threshold | car | motorcycle | bus | truck | three-wheeler | Islamabad-weighted |
|---|---|---|---|---|---|---|---|
| yolov8n @ 640 | 0.4 | 0.543 | 0.058 | 0.395 | 0.311 | 0.151 | 0.376 |
| yolov8n @ 640 | 0.25 | 0.696 | 0.117 | 0.5 | 0.422 | 0.3 | 0.496 |
| yolov8n @ 640 | 0.1 | 0.827 | 0.251 | 0.645 | 0.61 | 0.523 | 0.633 |
| yolov8m @ 640 | 0.4 | 0.828 | 0.288 | 0.726 | 0.618 | 0.398 | 0.647 |
| yolov8m @ 640 | 0.25 | 0.885 | 0.396 | 0.831 | 0.737 | 0.551 | 0.725 |
| yolov8m @ 640 | 0.1 | 0.929 | 0.532 | 0.911 | 0.837 | 0.728 | 0.802 |
| yolov8n @ 1280 | 0.4 | 0.706 | 0.162 | 0.46 | 0.394 | 0.226 | 0.513 |
| yolov8n @ 1280 | 0.25 | 0.809 | 0.262 | 0.532 | 0.554 | 0.428 | 0.619 |
| yolov8n @ 1280 | 0.1 | 0.894 | 0.4 | 0.685 | 0.717 | 0.67 | 0.727 |

## What the models call three-wheelers (auto-rickshaws), at conf 0.40

- yolov8n.pt:640: {'missed': 399, 'car': 21, 'truck': 35, 'bus': 15}
- yolov8m.pt:640: {'missed': 282, 'truck': 102, 'bus': 30, 'car': 55, 'motorcycle': 1}
- yolov8n.pt:1280: {'missed': 364, 'car': 32, 'truck': 53, 'motorcycle': 2, 'bus': 19}

## Notes

- Class mapping: car <- Hatchback/Sedan/SUV/MUV; motorcycle <- Two-wheeler; bus <- Bus/Mini-bus; truck <- Truck/LCV. Three-wheeler, Bicycle, Van, Tempo-traveller and Other have no clean COCO class: they are left out of the per-class scores (detections on them are not counted as false alarms) but included in the any-vehicle AP, the recall and the count error.
- BMD-45 two-wheeler boxes include the rider. Growing each detected motorcycle box to include the person on it was tried and lowered the motorcycle AP, so the plain boxes are reported.
- Count error = vehicles the deployed detector reports (conf >= 0.40) minus labelled vehicles; negative bias means it undercounts.
- Bengaluru, not Islamabad: similar CCTV viewpoint and South-Asian vehicle mix, but more three-wheelers than Islamabad. Treat these numbers as indicative for Islamabad Safe City cameras, not as a measurement there.

## Why motorcycles are missed (follow-up check, yolov8n @ 640)

- Not a box-shape artefact: counting a label as found when any vehicle detection's centre falls inside it (no IoU rule) gives about the same recall: motorcycle 0.08 at conf 0.40 and 0.18 at 0.25; car 0.52 / 0.67.
- Not tiny objects: the median two-wheeler label is 128 px tall in the 1080p frame (a quarter are under 85 px).
- Not detected as "person" instead: of 1,356 two-wheelers, at conf 0.40, 1,082 have no detection at all, 162 only a person, 101 a motorcycle and 11 another class.
- So the COCO model mostly does not see motorbikes from this camera angle in dense traffic. A bigger model or a larger input helps (table above) but does not close the gap; fine-tuning on this kind of footage is the real fix.
