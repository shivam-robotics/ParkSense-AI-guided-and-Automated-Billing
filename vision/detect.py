from pathlib import Path
import time
import cv2
from ultralytics import YOLO

VISION_DIR = Path(__file__).resolve().parent
WEIGHTS_PATH = VISION_DIR / "best.pt"
TRACKER_PATH = VISION_DIR / "bytetrack_parksense.yaml"

_model = YOLO(str(WEIGHTS_PATH))


def _iou(box_a, box_b):
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    if inter == 0:
        return 0.0
    area_a = max(1, (box_a[2] - box_a[0]) * (box_a[3] - box_a[1]))
    area_b = max(1, (box_b[2] - box_b[0]) * (box_b[3] - box_b[1]))
    return inter / (area_a + area_b - inter)


def reset_tracker():
    """Call between separate test videos to clear previous ByteTrack IDs."""
    predictor = getattr(_model, "predictor", None)
    if predictor is not None and hasattr(predictor, "trackers"):
        for tracker in predictor.trackers:
            tracker.reset()


def detect(frame, conf=0.45):
    """
    Detect and track paper cars on the original unwarped camera frame.

    Args:
        frame: BGR numpy array at original camera resolution (e.g. 1920x1080).
        conf: Minimum detection confidence threshold.

    Returns:
        List of dicts: [{"track_id": int, "box": [x1, y1, x2, y2]}, ...]
        Coordinates are clamped to frame bounds in original pixel space.
    """
    if frame is None or frame.size == 0:
        return []

    h, w = frame.shape[:2]
    results = _model.track(
        frame,
        conf=conf,
        persist=True,
        tracker=str(TRACKER_PATH),
        verbose=False,
    )

    raw = []
    if results and results[0].boxes is not None and results[0].boxes.id is not None:
        boxes = results[0].boxes.xyxy.cpu().numpy()
        track_ids = results[0].boxes.id.int().cpu().tolist()

        for box, track_id in zip(boxes, track_ids):
            x1 = max(0, min(w - 1, int(round(box[0]))))
            y1 = max(0, min(h - 1, int(round(box[1]))))
            x2 = max(0, min(w - 1, int(round(box[2]))))
            y2 = max(0, min(h - 1, int(round(box[3]))))
            if x2 > x1 and y2 > y1:
                raw.append({
                    "track_id": int(track_id),
                    "box": [x1, y1, x2, y2],
                })

    # Keep the older (smaller) track_id if hand occlusion splits one car into two close boxes
    raw.sort(key=lambda item: item["track_id"])
    detections = []
    for item in raw:
        bx = item["box"]
        cx = (bx[0] + bx[2]) * 0.5
        cy = (bx[1] + bx[3]) * 0.5
        is_duplicate = any(
            _iou(bx, kept["box"]) > 0.35
            or (
                kept["box"][0] <= cx <= kept["box"][2]
                and kept["box"][1] <= cy <= kept["box"][3]
            )
            for kept in detections
        )
        if not is_duplicate:
            detections.append(item)

    return detections


if __name__ == "__main__":
    # Integer index (0 or 1) for live landscape OBS Virtual Camera, or path to a video file
    SOURCE = 1
    ROTATE_CCW_90 = False  # Set True only for raw portrait training_video.mp4

    cap = cv2.VideoCapture(SOURCE)
    fps_samples = []

    while True:
        t0 = time.perf_counter()
        ret, frame = cap.read()
        if not ret:
            break

        if ROTATE_CCW_90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

        cars = detect(frame)
        fps = 1.0 / max(time.perf_counter() - t0, 1e-6)
        fps_samples.append(fps)

        for car in cars:
            x1, y1, x2, y2 = car["box"]
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(
                frame,
                f"ID {car['track_id']}",
                (x1, max(25, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 255, 0),
                2,
            )

        cv2.putText(
            frame,
            f"FPS: {fps:.1f} | Cars: {len(cars)}",
            (25, 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.1,
            (0, 255, 255),
            3,
        )
        cv2.imshow("ParkSense Vision Check (Q = Quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    if fps_samples:
        print(f"Average FPS: {sum(fps_samples) / len(fps_samples):.1f}")
