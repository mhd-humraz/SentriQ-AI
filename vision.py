"""Small CPU baseline for sparse scenes. No tracking or identity data."""

import cv2, detectors


def sample(path):
    detector = cv2.HOGDescriptor()
    detector.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    reader = cv2.VideoCapture(str(path))
    observations = []
    try:
        fps = reader.get(cv2.CAP_PROP_FPS)
        if not 0 < fps <= 120:
            raise ValueError("Invalid frame rate")
        for frame_index in range(12 * round(fps)):
            if not reader.grab():
                break
            if frame_index % round(fps):
                continue
            ok, frame = reader.retrieve()
            if not ok:
                raise ValueError("Incomplete frame")
            height, width = frame.shape[:2]
            scale = min(1, 640 / width, 480 / height)
            if height * scale < 128 or width * scale < 64:
                raise ValueError("Resolution too small for pedestrian detection")
            image = cv2.resize(frame, None, fx=scale, fy=scale)
            boxes, _ = detector.detectMultiScale(
                image, winStride=(8, 8), padding=(8, 8), scale=1.08
            )
            count = len(boxes)
            model = "HOG"
            if detectors.available("pose"):
                count = len(detectors.detect(image))
                model = "YOLOv8n pose"
            observations.append(
                {
                    "seconds": round(frame_index / fps, 2),
                    "detections": count,
                    "model": model,
                }
            )
    finally:
        reader.release()
    if not observations:
        raise ValueError("No decodable samples")
    return observations
