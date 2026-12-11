UCN YOLO TRAINING ADD-ON

Este paquete NO requiere pedestrian_counter_lab ni el toolkit de anotación.
Se integra directamente con la carpeta data/yolo_dataset que ya tienes.

1) Descomprime este ZIP dentro de:
   C:\Users\Yumr0\Desktop\ucn_dataset_toolkit_v2_incremental_review

2) Comprueba que la estructura quede así:
   ucn_dataset_toolkit_v2_incremental_review\
     data\yolo_dataset\data.yaml
     data\yolo_dataset\images\train\
     data\yolo_dataset\images\val\
     data\yolo_dataset\images\test\
     data\yolo_dataset\labels\train\
     data\yolo_dataset\labels\val\
     data\yolo_dataset\labels\test\
     ucn_yolo_training_v1\train_model.py
     ucn_yolo_training_v1\compare_models.py
     ucn_yolo_training_v1\training_utils.py

3) Abre CMD o PowerShell en la carpeta raíz
   C:\Users\Yumr0\Desktop\ucn_dataset_toolkit_v2_incremental_review

4) Usa el entorno virtual existente si todavía lo tienes. Si no, crea uno:
   py -3.10 -m venv .venv
   .venv\Scripts\activate
   python -m pip install --upgrade pip
   pip install -r ucn_yolo_training_v1\requirements-training.txt

   Si py -3.10 no está disponible, usa: python -m venv .venv

5) Smoke test (3 epochs):
   python ucn_yolo_training_v1\train_model.py --data data\yolo_dataset\data.yaml --epochs 3 --name smoke_test

6) Entrenamiento definitivo (solo después de que el smoke test funcione):
   python ucn_yolo_training_v1\train_model.py --data data\yolo_dataset\data.yaml

7) Al finalizar, comparar primero sobre validation:
   python ucn_yolo_training_v1\compare_models.py --data data\yolo_dataset\data.yaml --baseline yolo11s.pt --custom runs\ucn\yolo11s_custom_v1\weights\best.pt --split val

8) Solo cuando el modelo y umbrales estén congelados, ejecutar la comparación final en test:
   python ucn_yolo_training_v1\compare_models.py --data data\yolo_dataset\data.yaml --baseline yolo11s.pt --custom runs\ucn\yolo11s_custom_v1\weights\best.pt --split test

Notas:
- Ejecuta los comandos desde la carpeta raíz, no desde ucn_yolo_training_v1.
- El entrenamiento usa CPU por defecto porque tu PyTorch no detectó CUDA/ROCm.
- No muevas ni renombres data/yolo_dataset.
- Los resultados se guardan en runs/ dentro de esta carpeta raíz.
- Guarda una copia de data/yolo_dataset y sus manifiestos antes de entrenar.
