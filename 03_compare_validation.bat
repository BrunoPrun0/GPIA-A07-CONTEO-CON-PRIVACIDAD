@echo off
python ucn_yolo_training_v1\compare_models.py --data data\yolo_dataset\data.yaml --baseline yolo11s.pt --custom runs\ucn\yolo11s_custom_v1\weights\best.pt --split val
pause
