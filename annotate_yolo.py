#!/usr/bin/env python3
"""Minimal local bounding-box annotator exporting YOLO Detection labels.

One class only: person (class id 0).
Mouse: left-click + drag to create a box.
Keys: S save+next, E save explicit empty label+next, U undo,
      C clear, P previous, Q quit.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
REVIEWED_STATUSES = {"reviewed", "reviewed_empty"}


def needs_human_review(image_path: Path, image_dir: Path, label_dir: Path, status_records: dict[str, dict]) -> bool:
    """Return True unless image has an existing label explicitly marked reviewed."""
    record = status_records.get(image_path.name, {})
    status = record.get("status", "")
    relative = image_path.relative_to(image_dir)
    label_path = (label_dir / relative).with_suffix(".txt")
    return not (status in REVIEWED_STATUSES and label_path.is_file())


def yolo_to_xyxy(line: str, width: int, height: int):
    parts = line.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Etiqueta inválida (se esperan 5 columnas): {line}")
    cls, xc, yc, bw, bh = map(float, parts)
    x1 = (xc - bw / 2) * width
    y1 = (yc - bh / 2) * height
    x2 = (xc + bw / 2) * width
    y2 = (yc + bh / 2) * height
    return int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2))


def xyxy_to_yolo(box, width: int, height: int) -> str:
    x1, y1, x2, y2 = box
    x1 = max(0.0, min(float(width), x1)); x2 = max(0.0, min(float(width), x2))
    y1 = max(0.0, min(float(height), y1)); y2 = max(0.0, min(float(height), y2))
    if x2 <= x1 or y2 <= y1:
        raise ValueError("Caja con ancho o alto cero.")
    xc = ((x1 + x2) / 2) / width
    yc = ((y1 + y2) / 2) / height
    bw = (x2 - x1) / width
    bh = (y2 - y1) / height
    return f"0 {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}"


class AnnotationUI:
    def __init__(self, image_dir: Path, label_dir: Path, max_width: int, max_height: int, start_index: int, status_path: Path | None = None, only_unreviewed: bool = False):
        self.image_dir = image_dir
        self.label_dir = label_dir
        self.status_path = status_path or (label_dir.parent / "annotation_status.csv")
        self.status_records = self.read_status()
        all_images = sorted(p for p in image_dir.rglob("*") if p.suffix.lower() in IMAGE_EXTENSIONS)
        if only_unreviewed:
            self.images = [p for p in all_images if needs_human_review(p, image_dir, label_dir, self.status_records)]
            print(f"Modo solo pendientes: {len(self.images)} por revisar de {len(all_images)} imágenes.")
        else:
            self.images = all_images
        if not self.images:
            raise RuntimeError(f"No hay imágenes pendientes para revisar en {image_dir}" if only_unreviewed else f"No se encontraron imágenes en {image_dir}")
        self.max_width = max_width
        self.max_height = max_height
        self.index = max(0, min(start_index, len(self.images) - 1))
        self.boxes: list[tuple[int, int, int, int]] = []
        self.selected_box: int | None = None
        self.saved_signature: tuple | None = None
        self.dirty = False
        self.selected_box = None
        self.dragging = False
        self.drag_start = None
        self.drag_current = None
        self.image = None
        self.preview = None
        self.scale = 1.0
        self.window = "UCN YOLO Annotator | dibuja cajas con click + arrastre"

    def read_status(self) -> dict[str, dict]:
        if not self.status_path.exists():
            return {}
        with self.status_path.open("r", newline="", encoding="utf-8-sig") as f:
            return {row["image_filename"]: row for row in csv.DictReader(f) if row.get("image_filename")}

    def write_status(self, image_path: Path, status: str) -> None:
        previous = self.status_records.get(image_path.name, {})
        self.status_records[image_path.name] = {
            "image_filename": image_path.name,
            "status": status,
            "model": previous.get("model", ""),
            "imgsz": previous.get("imgsz", ""),
            "conf": previous.get("conf", ""),
            "iou": previous.get("iou", ""),
            "detections": previous.get("detections", ""),
        }
        self.status_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.status_path.with_suffix(self.status_path.suffix + ".tmp")
        with tmp.open("w", newline="", encoding="utf-8") as f:
            fields = ["image_filename", "status", "model", "imgsz", "conf", "iou", "detections"]
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for key in sorted(self.status_records):
                writer.writerow({field: self.status_records[key].get(field, "") for field in fields})
        tmp.replace(self.status_path)

    def label_path(self, image_path: Path) -> Path:
        rel = image_path.relative_to(self.image_dir)
        return (self.label_dir / rel).with_suffix(".txt")

    def load_current(self):
        path = self.images[self.index]
        self.image = cv2.imread(str(path))
        if self.image is None:
            raise RuntimeError(f"No se pudo leer: {path}")
        h, w = self.image.shape[:2]
        self.scale = min(self.max_width / w, self.max_height / h, 1.0)
        label = self.label_path(path)
        self.boxes = []
        if label.exists():
            for line in label.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                parts = line.split()
                if int(float(parts[0])) != 0:
                    continue
                self.boxes.append(yolo_to_xyxy(line, w, h))
        self.dirty = False
        self.selected_box = None
        self.dragging = False
        self.drag_mode = None
        self.drag_start = None
        self.drag_current = None
        self.drag_original = None
        self.drag_corner = None

    def _box_at(self, x: int, y: int):
        candidates = []
        for i, (x1, y1, x2, y2) in enumerate(self.boxes):
            if x1 <= x <= x2 and y1 <= y <= y2:
                candidates.append(((x2 - x1) * (y2 - y1), i))
        return min(candidates)[1] if candidates else None

    def _corner_at(self, x: int, y: int, box_index: int, tolerance: int = 14):
        x1, y1, x2, y2 = self.boxes[box_index]
        corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        distances = [((cx - x) ** 2 + (cy - y) ** 2, idx) for idx, (cx, cy) in enumerate(corners)]
        distance, idx = min(distances)
        return idx if distance <= tolerance * tolerance else None

    def mouse(self, event, x, y, flags, param):
        if self.image is None:
            return
        ox = int(round(x / self.scale))
        oy = int(round(y / self.scale))
        h, w = self.image.shape[:2]
        ox = max(0, min(w - 1, ox)); oy = max(0, min(h - 1, oy))

        if event == cv2.EVENT_RBUTTONDOWN:
            # Right-click selects the smallest box containing the point.
            self.selected_box = self._box_at(ox, oy)
            return

        if event == cv2.EVENT_LBUTTONDOWN:
            self.dragging = True
            self.drag_start = (ox, oy)
            self.drag_current = (ox, oy)
            self.drag_original = None
            self.drag_corner = None
            if self.selected_box is not None and self.selected_box < len(self.boxes):
                corner = self._corner_at(ox, oy, self.selected_box)
                if corner is not None:
                    self.drag_mode = "resize"
                    self.drag_corner = corner
                    self.drag_original = self.boxes[self.selected_box]
                    return
            hit = self._box_at(ox, oy)
            if hit is not None:
                self.selected_box = hit
                self.drag_mode = "move"
                self.drag_original = self.boxes[hit]
            else:
                self.selected_box = None
                self.drag_mode = "draw"

        elif event == cv2.EVENT_MOUSEMOVE and self.dragging:
            self.drag_current = (ox, oy)
            if self.drag_mode in ("move", "resize") and self.selected_box is not None and self.drag_original:
                x1, y1, x2, y2 = self.drag_original
                if self.drag_mode == "move":
                    dx, dy = ox - self.drag_start[0], oy - self.drag_start[1]
                    bw, bh = x2 - x1, y2 - y1
                    nx1 = max(0, min(w - bw, x1 + dx))
                    ny1 = max(0, min(h - bh, y1 + dy))
                    self.boxes[self.selected_box] = (nx1, ny1, nx1 + bw, ny1 + bh)
                else:
                    # Resize using the opposite corner as a fixed anchor.
                    anchors = [(x2, y2), (x1, y2), (x1, y1), (x2, y1)]
                    ax, ay = anchors[self.drag_corner]
                    box = (min(ax, ox), min(ay, oy), max(ax, ox), max(ay, oy))
                    if box[2] - box[0] >= 4 and box[3] - box[1] >= 4:
                        self.boxes[self.selected_box] = box

        elif event == cv2.EVENT_LBUTTONUP and self.dragging:
            self.dragging = False
            self.drag_current = (ox, oy)
            if self.drag_mode == "draw":
                x1, y1 = self.drag_start
                x2, y2 = self.drag_current
                box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
                if box[2] - box[0] >= 4 and box[3] - box[1] >= 4:
                    self.boxes.append(box)
                    self.selected_box = len(self.boxes) - 1
                    self.dirty = True
            elif self.drag_mode in ("move", "resize") and self.selected_box is not None:
                if self.boxes[self.selected_box] != self.drag_original:
                    self.dirty = True
            self.drag_mode = None
            self.drag_original = None
            self.drag_corner = None

    def render(self):
        h, w = self.image.shape[:2]
        out = cv2.resize(self.image, (int(w * self.scale), int(h * self.scale)), interpolation=cv2.INTER_AREA)
        for i, (x1, y1, x2, y2) in enumerate(self.boxes):
            p1 = (int(x1 * self.scale), int(y1 * self.scale))
            p2 = (int(x2 * self.scale), int(y2 * self.scale))
            color = (0, 165, 255) if i == self.selected_box else (40, 220, 70)
            cv2.rectangle(out, p1, p2, color, 2)
            cv2.putText(out, f"person {i+1}", (p1[0], max(18, p1[1] - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        if self.dragging and self.drag_start and self.drag_current:
            p1 = tuple(int(v * self.scale) for v in self.drag_start)
            p2 = tuple(int(v * self.scale) for v in self.drag_current)
            cv2.rectangle(out, p1, p2, (0, 210, 255), 2)
        name = self.images[self.index].name
        label = self.label_path(self.images[self.index])
        record = self.status_records.get(name, {})
        status = record.get("status", "")
        if self.dirty:
            state = "CAMBIOS SIN GUARDAR"
        elif status == "preannotated":
            state = "PREANOTADO - REVISAR"
        elif status in ("reviewed", "reviewed_empty"):
            state = "REVISADO"
        else:
            state = "ETIQUETADO / PENDIENTE DE VERIFICAR" if label.exists() else "PENDIENTE"
        lines = [
            f"{self.index + 1}/{len(self.images)} | {name} | {state} | personas: {len(self.boxes)}",
            "Izq fuera: agregar | Izq dentro: mover | Arrastrar esquina: redimensionar",
            "Der-click: seleccionar | D: eliminar seleccionada | S: guardar+sig.",
            "E: confirmar sin personas+sig. | U: deshacer ultima | C: limpiar",
            "P: anterior | Q: salir",
        ]
        y = 24
        for line in lines:
            cv2.putText(out, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 3, cv2.LINE_AA)
            cv2.putText(out, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (20, 20, 20), 1, cv2.LINE_AA)
            y += 25
        return out

    def save(self, explicit_empty=False):
        image_path = self.images[self.index]
        h, w = self.image.shape[:2]
        label_path = self.label_path(image_path)
        label_path.parent.mkdir(parents=True, exist_ok=True)
        if explicit_empty:
            text = ""
        else:
            text = "\n".join(xyxy_to_yolo(box, w, h) for box in self.boxes)
            if not text:
                print("No hay cajas. Pulsa E para confirmar que esta imagen no contiene personas.")
                return False
        temp = label_path.with_suffix(".txt.tmp")
        temp.write_text(text + ("\n" if text else ""), encoding="utf-8")
        temp.replace(label_path)
        self.dirty = False
        self.write_status(image_path, "reviewed_empty" if explicit_empty else "reviewed")
        print(f"[REVISADO] {label_path} | personas={len(self.boxes)}")
        return True

    def navigate(self, new_index):
        if self.dirty:
            print("Hay cambios sin guardar. Pulsa S para guardar o Q para salir y resolverlo.")
            return
        if 0 <= new_index < len(self.images):
            self.index = new_index
            self.load_current()

    def run(self):
        cv2.namedWindow(self.window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(self.window, self.mouse)
        self.load_current()
        try:
            while True:
                cv2.imshow(self.window, self.render())
                key = cv2.waitKey(20) & 0xFF
                if key == 255:
                    continue
                if key == ord('q') or key == 27:
                    if self.dirty:
                        print("Saliendo: los cambios no guardados de esta imagen se descartarán. Pulsa S para guardarlos antes de salir.")
                    break
                elif key == ord('s'):
                    if self.save():
                        if self.index == len(self.images) - 1:
                            print("Fin de las imágenes.")
                        else:
                            self.navigate(self.index + 1)
                elif key == ord('e'):
                    if self.save(explicit_empty=True) and self.index < len(self.images) - 1:
                        self.navigate(self.index + 1)
                elif key == ord('d') or key in (8, 127):
                    if self.selected_box is not None and 0 <= self.selected_box < len(self.boxes):
                        removed = self.boxes.pop(self.selected_box)
                        print(f"[ELIMINADA] Caja {self.selected_box + 1}")
                        self.selected_box = None
                        self.dirty = True
                    else:
                        print("Selecciona una caja con click derecho antes de eliminarla.")
                elif key == ord('u'):
                    if self.boxes:
                        self.boxes.pop()
                        self.selected_box = None
                        self.dirty = True
                elif key == ord('c'):
                    self.boxes.clear()
                    self.selected_box = None
                    self.dirty = True
                elif key == ord('p'):
                    self.navigate(self.index - 1)
        finally:
            cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser(description="Anotador local de bounding boxes para YOLO (clase person=0).")
    p.add_argument("--images", default="data/curated/images")
    p.add_argument("--labels", default="data/curated/labels")
    p.add_argument("--max-width", type=int, default=1400)
    p.add_argument("--max-height", type=int, default=850)
    p.add_argument("--start-index", type=int, default=0)
    p.add_argument("--status", default=None, help="CSV de estado; default <labels parent>/annotation_status.csv")
    p.add_argument("--only-unreviewed", action="store_true", help="Muestra solo imágenes no marcadas como reviewed/reviewed_empty; conserva fuera de la revisión las ya verificadas.")
    args = p.parse_args()
    status_path = Path(args.status).resolve() if args.status else None
    ui = AnnotationUI(Path(args.images).resolve(), Path(args.labels).resolve(), args.max_width, args.max_height, args.start_index, status_path, args.only_unreviewed)
    ui.run()


if __name__ == "__main__":
    main()
