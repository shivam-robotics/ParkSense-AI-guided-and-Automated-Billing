
import cv2

print("ParkSense USB Camera Test")
print("Checking camera indexes 0 to 5...")

for index in range(6):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)

    if not cap.isOpened():
        print(f"Camera {index}: Not available")
        cap.release()
        continue

    print(f"\nCamera {index}: Connected")

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Unable to read frame.")
            break

        height, width = frame.shape[:2]

        cv2.putText(
            frame,
            f"Camera Index: {index} | {width}x{height}",
            (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.imshow(f"Camera Test - Index {index}", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("n"):
            break

        if key == ord("q"):
            cap.release()
            cv2.destroyAllWindows()
            print("Camera test stopped.")
            raise SystemExit

    cap.release()
    cv2.destroyAllWindows()

print("Camera scan completed.")
