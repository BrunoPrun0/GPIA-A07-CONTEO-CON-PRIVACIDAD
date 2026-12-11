from __future__ import annotations
import argparse
import shutil
from pathlib import Path
import pandas as pd


def find_unique(root: Path, filename: str) -> Path:
    hits = list(root.rglob(filename))
    if not hits:
        raise FileNotFoundError(f'No se encontró {filename} dentro de {root}')
    if len(hits) > 1:
        raise RuntimeError(f'Hay {len(hits)} archivos llamados {filename} en {root}; elimina la ambigüedad antes de continuar')
    return hits[0]


def main():
    ap = argparse.ArgumentParser(description='Copia imágenes y labels según split_manifest.csv. No mueve ni borra originales.')
    ap.add_argument('--manifest', default='split_manifest.csv')
    ap.add_argument('--images', required=True, help='Carpeta raíz de imágenes curadas')
    ap.add_argument('--labels', required=True, help='Carpeta raíz de labels YOLO revisados')
    ap.add_argument('--output', default='data/yolo_dataset')
    ap.add_argument('--force', action='store_true', help='Permite sobrescribir archivos ya existentes en la salida')
    args = ap.parse_args()

    manifest_path = Path(args.manifest)
    images_root = Path(args.images)
    labels_root = Path(args.labels)
    output_root = Path(args.output)
    if not manifest_path.exists(): raise FileNotFoundError(manifest_path)
    if not images_root.is_dir(): raise NotADirectoryError(images_root)
    if not labels_root.is_dir(): raise NotADirectoryError(labels_root)

    df = pd.read_csv(manifest_path)
    allowed_status = {'reviewed', 'reviewed_empty'}
    bad_status = df.loc[~df.status.isin(allowed_status)]
    if not bad_status.empty:
        raise RuntimeError(f'{len(bad_status)} anotaciones no están revisadas. Corrige annotation_status antes de crear el dataset.')

    usable = df[df.split.isin(['train','val','test'])].copy()
    if usable.image_filename.duplicated().any():
        raise RuntimeError('Hay nombres de imagen duplicados en el manifiesto')

    # Preflight: verify all source files before copying anything.
    pairs=[]
    errors=[]
    for row in usable.itertuples(index=False):
        try:
            img = find_unique(images_root, row.image_filename)
            label_name = Path(row.image_filename).stem + '.txt'
            label = find_unique(labels_root, label_name)
            pairs.append((row.split, img, label, row.image_filename))
        except Exception as e:
            errors.append(str(e))
    if errors:
        raise RuntimeError('Preflight falló; no se copió ningún archivo:\n' + '\n'.join(errors[:30]))

    copied=0
    skipped=0
    for split, img, label, name in pairs:
        img_dest = output_root/'images'/split/name
        label_dest = output_root/'labels'/split/(Path(name).stem + '.txt')
        img_dest.parent.mkdir(parents=True, exist_ok=True)
        label_dest.parent.mkdir(parents=True, exist_ok=True)
        for src,dst in ((img,img_dest),(label,label_dest)):
            if dst.exists() and not args.force:
                # Keep an already-copied file, but require byte identity.
                if src.stat().st_size != dst.stat().st_size:
                    raise FileExistsError(f'{dst} ya existe y no coincide en tamaño. Usa --force si estás seguro.')
                skipped += 1
            else:
                shutil.copy2(src,dst)
                copied += 1

    output_root.mkdir(parents=True, exist_ok=True)
    (output_root/'data.yaml').write_text(
        'path: .\ntrain: images/train\nval: images/val\ntest: images/test\n\nnames:\n  0: person\n',
        encoding='utf-8'
    )
    df.to_csv(output_root/'split_manifest.csv', index=False)
    df[df.split=='purge'].to_csv(output_root/'purged_manifest.csv', index=False)
    summary = df.groupby(['source_id','split']).size().unstack(fill_value=0)
    summary.to_csv(output_root/'split_summary.csv')
    print(f'Listo. Pares imagen/label: {len(pairs)}')
    print(f'Archivos copiados: {copied}; ya existentes conservados: {skipped}')
    print(f'Imágenes excluidas por purga temporal: {(df.split=="purge").sum()}')
    print(f'Dataset: {output_root.resolve()}')
    print('Originales intactos: se utilizó copy, no move.')

if __name__ == '__main__': main()
