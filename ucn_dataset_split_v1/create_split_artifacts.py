from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path('/mnt/data/ucn_dataset_split_v1')
M = Path('/mnt/data/frames_manifest.csv')
S = Path('/mnt/data/annotation_status.csv')

manifest = pd.read_csv(M)
status = pd.read_csv(S)
if manifest['image_filename'].duplicated().any():
    raise ValueError('Duplicate image_filename in frames_manifest.csv')
if status['image_filename'].duplicated().any():
    raise ValueError('Duplicate image_filename in annotation_status.csv')

df = manifest.merge(status, on='image_filename', how='outer', validate='one_to_one', indicator=True)
if not (df['_merge'] == 'both').all():
    raise ValueError('Manifest and annotation_status do not match one-to-one')
df = df.drop(columns=['_merge'])
if len(df) != 506:
    print(f'WARNING: expected 506 rows from conversation, found {len(df)}')
invalid = df[~df['status'].isin(['reviewed', 'reviewed_empty'])]
if len(invalid):
    raise ValueError(f'{len(invalid)} images are not fully reviewed')

source_names = {
    'video_4min': 'video4min.mkv',
    'video_11am': 'video11am.mkv',
    'video_12pm': 'video12pm.mkv',
}
assignments=[]
reasons=[]
blocks=[]
for r in df.itertuples(index=False):
    sid = str(r.source_id)
    t = float(r.timestamp_seconds)
    block = int(t // 600)  # 10-minute blocks
    split = 'purge'
    reason = 'timestamp_outside_defined_intervals'

    if sid == 'video_4min':
        split = 'train'
        reason = 'entire_4min_video_train_only_previously_used_for_model_selection'
    elif sid == 'video_11am':
        if 600 <= t < 1800 or 2400 <= t < 3600:
            split = 'train'
            reason = '11am_train_blocks_10-30_and_40-60min_including_manual_hard_examples'
        elif 0 <= t < 600 or 1800 <= t < 2400:
            split = 'val'
            reason = '11am_validation_blocks_0-10_and_30-40min'
    elif sid == 'video_12pm':
        if 0 <= t < 600 or 3000 <= t < 4200:
            split = 'train'
            reason = '12pm_train_blocks_0-10_and_50-70min; includes all targeted_occlusion_frames'
        elif 600 <= t < 1200:
            split = 'val'
            reason = '12pm_validation_block_10-20min'
        elif 1200 <= t < 3000 or 4200 <= t < 5400:
            split = 'test'
            reason = '12pm_heldout_test_blocks_20-50_and_70-90min'

    # Exclude periodic frames close to boundaries between different splits.
    boundaries = {
        'video_11am': [600, 1800, 2400],
        'video_12pm': [600, 1200, 3000, 4200],
    }.get(sid, [])
    close_boundary = next((b for b in boundaries if abs(t - b) <= 30), None)
    if close_boundary is not None:
        split = 'purge'
        reason = f'temporal_purge_within_30s_of_split_boundary_{close_boundary}s'

    # All hand-selected frames (capture_reason=manual_key) must remain in train.
    # If any future manifest violates this rule, fail loudly rather than leak it.
    if str(r.capture_reason) == 'manual_key' and split != 'train':
        raise ValueError(f'Manual hard-example frame not assigned to train: {r.image_filename} ({sid}, {t})')

    assignments.append(split)
    reasons.append(reason)
    blocks.append(block)

df['block_10min'] = blocks
df['split'] = assignments
df['split_reason'] = reasons
df['source_video_normalized'] = df['source_id'].map(source_names).fillna(df['source_video'])
# Preserve the old local path only for audit; note it differed for some 12pm captures.
df['source_video_original_path'] = df['source_video']
# Rename detector count to avoid confusing preannotation output with final GT boxes.
df = df.rename(columns={'detections': 'preannotation_detection_count'})

# Output columns, retain annotation metadata for traceability.
cols = [
    'image_filename','source_id','source_video_normalized','source_video_original_path',
    'frame_index','timestamp_seconds','block_10min','capture_reason','fps_source','width','height',
    'status','model','imgsz','conf','iou','preannotation_detection_count','split','split_reason'
]
df = df[cols].sort_values(['source_id','timestamp_seconds','image_filename']).reset_index(drop=True)
df.to_csv(BASE/'split_manifest.csv', index=False)
df[df.split=='purge'].to_csv(BASE/'purged_manifest.csv', index=False)

summary = (df.groupby(['source_id','split'], dropna=False).size().unstack(fill_value=0)
           .reindex(columns=['train','val','test','purge'], fill_value=0))
summary.loc['TOTAL'] = summary.sum(axis=0)
summary.to_csv(BASE/'split_summary.csv')

reason_summary = (df.groupby(['source_id','capture_reason','split']).size().rename('images').reset_index())
reason_summary.to_csv(BASE/'split_reason_summary.csv', index=False)

# Basic QA report
lines = []
lines.append(f'Total image rows: {len(df)}')
lines.append(f'Fully reviewed: {int(df.status.isin(["reviewed","reviewed_empty"]).sum())}')
lines.append('Status counts:')
for k,v in df.status.value_counts().items(): lines.append(f'  {k}: {v}')
lines.append('Split counts:')
for k,v in df.split.value_counts().items(): lines.append(f'  {k}: {v}')
lines.append('Manual-key distribution:')
for (sid, sp), v in df[df.capture_reason=='manual_key'].groupby(['source_id','split']).size().items():
    lines.append(f'  {sid} / {sp}: {v}')
lines.append('Source video path variants (metadata only):')
for sid,g in df.groupby('source_id'):
    vals = g.source_video_original_path.dropna().unique()
    lines.append(f'  {sid}: {len(vals)} path variant(s)')
(BASE/'qa_report.txt').write_text('\n'.join(lines), encoding='utf-8')
print('\n'.join(lines))
