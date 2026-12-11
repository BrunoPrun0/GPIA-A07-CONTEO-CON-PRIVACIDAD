from pathlib import Path

from annotate_yolo import needs_human_review


def test_reviewed_image_is_skipped(tmp_path):
    images = tmp_path / "images"
    labels = tmp_path / "labels"
    images.mkdir(); labels.mkdir()
    image = images / "frame_001.jpg"
    image.write_bytes(b"image")
    (labels / "frame_001.txt").write_text("", encoding="utf-8")
    status = {"frame_001.jpg": {"status": "reviewed_empty"}}
    assert needs_human_review(image, images, labels, status) is False


def test_preannotated_image_stays_pending(tmp_path):
    images = tmp_path / "images"
    labels = tmp_path / "labels"
    images.mkdir(); labels.mkdir()
    image = images / "frame_002.jpg"
    image.write_bytes(b"image")
    (labels / "frame_002.txt").write_text("0 0.5 0.5 0.2 0.4\n", encoding="utf-8")
    status = {"frame_002.jpg": {"status": "preannotated"}}
    assert needs_human_review(image, images, labels, status) is True


def test_missing_status_is_pending_even_when_label_exists(tmp_path):
    images = tmp_path / "images"
    labels = tmp_path / "labels"
    images.mkdir(); labels.mkdir()
    image = images / "frame_003.jpg"
    image.write_bytes(b"image")
    (labels / "frame_003.txt").write_text("", encoding="utf-8")
    assert needs_human_review(image, images, labels, {}) is True
