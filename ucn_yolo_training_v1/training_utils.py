from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}


def resolve_dataset_yaml(data_yaml: str | Path) -> tuple[Path, dict[str, Any]]:
    """Load dataset YAML and write a copy with an absolute dataset root."""
    yaml_path = Path(data_yaml).expanduser().resolve()
    if not yaml_path.is_file():
        raise FileNotFoundError(f'No existe el archivo data.yaml: {yaml_path}')

    config = yaml.safe_load(yaml_path.read_text(encoding='utf-8')) or {}
    configured_root = config.get('path', '.')
    root = Path(configured_root)
    if not root.is_absolute():
        root = (yaml_path.parent / root).resolve()

    names = config.get('names')
    if isinstance(names, dict):
        names = {int(k): str(v) for k, v in names.items()}
    elif isinstance(names, list):
        names = {i: str(v) for i, v in enumerate(names)}
    else:
        names = {0: 'person'}

    if 0 not in names or names[0].strip().lower() != 'person':
        raise ValueError(f'La clase 0 debe ser person. Se encontró: {names}')
    if len(names) != 1:
        raise ValueError(f'Este entrenamiento espera una sola clase (person, ID 0). Clases detectadas: {names}')

    resolved: dict[str, Any] = {
        'path': str(root),
        'names': names,
        'nc': 1,
    }
    for split in ('train', 'val', 'test'):
        value = config.get(split)
        if value is None:
            continue
        if isinstance(value, list):
            resolved[split] = [str(v) for v in value]
        else:
            resolved[split] = str(value)

    resolved_path = yaml_path.parent / 'data_resolved.yaml'
    resolved_path.write_text(yaml.safe_dump(resolved, sort_keys=False, allow_unicode=True), encoding='utf-8')
    return resolved_path, resolved


def _split_path(root: Path, value: str | list[str]) -> list[Path]:
    values = value if isinstance(value, list) else [value]
    paths = []
    for item in values:
        p = Path(item)
        paths.append(p if p.is_absolute() else (root / p).resolve())
    return paths


def _label_rows(label_path: Path) -> tuple[int, list[str]]:
    if not label_path.exists():
        raise FileNotFoundError(f'Falta label: {label_path}')
    text = label_path.read_text(encoding='utf-8').strip()
    if not text:
        return 0, []  # Negative image: no person annotation.
    rows = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f'{label_path}:{line_no}: se esperaban 5 columnas YOLO, se encontraron {len(fields)}')
        try:
            cls = int(float(fields[0]))
            coords = [float(x) for x in fields[1:]]
        except ValueError as exc:
            raise ValueError(f'{label_path}:{line_no}: contiene valores no numéricos') from exc
        if cls != 0:
            raise ValueError(f'{label_path}:{line_no}: clase {cls}; se esperaba clase 0 (person)')
        if any(x < 0 or x > 1 for x in coords):
            raise ValueError(f'{label_path}:{line_no}: coordenadas fuera del rango normalizado [0,1]')
        if coords[2] <= 0 or coords[3] <= 0:
            raise ValueError(f'{label_path}:{line_no}: ancho y alto deben ser positivos')
        rows.append(line)
    return len(rows), rows


def audit_dataset(data_yaml: str | Path, require_test: bool = True) -> dict[str, dict[str, int]]:
    resolved_yaml, config = resolve_dataset_yaml(data_yaml)
    root = Path(config['path'])
    summary: dict[str, dict[str, int]] = {}

    for split in ('train', 'val', 'test'):
        if split not in config:
            if split == 'test' and not require_test:
                continue
            raise ValueError(f'data.yaml no define el conjunto {split}')
        image_dirs = _split_path(root, config[split])
        images: list[Path] = []
        for image_dir in image_dirs:
            if not image_dir.is_dir():
                raise NotADirectoryError(f'No existe la carpeta de imágenes de {split}: {image_dir}')
            images.extend(p for p in image_dir.rglob('*') if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
        if not images:
            raise RuntimeError(f'No se encontraron imágenes en {split}')

        label_roots = []
        for image_dir in image_dirs:
            # Standard YOLO layout: images/<split> -> labels/<split>
            parts = list(image_dir.parts)
            if 'images' not in parts:
                raise ValueError(f'La ruta de imágenes debe contener una carpeta images/: {image_dir}')
            idx = len(parts) - 1 - parts[::-1].index('images')
            label_root = Path(*parts[:idx], 'labels', *parts[idx + 1:])
            label_roots.append(label_root)

        total_instances = 0
        empty_labels = 0
        missing = []
        duplicate_stems = set()
        seen_stems = set()
        # The current project uses flat image split directories. Recursive lookup is retained
        # so nested folders are also checked against the corresponding relative label path.
        for image in images:
            rel_image = None
            for image_dir, label_root in zip(image_dirs, label_roots):
                try:
                    rel_image = image.relative_to(image_dir)
                    matched_label = (label_root / rel_image).with_suffix('.txt')
                    break
                except ValueError:
                    continue
            if rel_image is None:
                raise RuntimeError(f'No se pudo relacionar imagen con su carpeta: {image}')
            if image.stem in seen_stems and not rel_image.parent.parts:
                duplicate_stems.add(image.stem)
            seen_stems.add(image.stem)
            if not matched_label.is_file():
                missing.append(str(matched_label))
                continue
            count, _ = _label_rows(matched_label)
            total_instances += count
            empty_labels += int(count == 0)
        if missing:
            raise RuntimeError(f'{split}: faltan {len(missing)} labels. Ejemplos: {missing[:5]}')
        if duplicate_stems:
            raise RuntimeError(f'{split}: nombres base duplicados: {sorted(duplicate_stems)[:5]}')
        summary[split] = {
            'images': len(images),
            'instances': total_instances,
            'empty_labels': empty_labels,
        }

    print(f'Dataset YAML resuelto: {resolved_yaml}')
    for split, stats in summary.items():
        print(f"{split:>5}: {stats['images']} imágenes | {stats['instances']} personas | {stats['empty_labels']} labels vacíos")
    return summary
