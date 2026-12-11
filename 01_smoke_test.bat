@echo off
python ucn_yolo_training_v1\train_model.py --data data\yolo_dataset\data.yaml --epochs 3 --name smoke_test
pause
