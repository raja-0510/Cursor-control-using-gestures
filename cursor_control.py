import cv2
import mediapipe as mp
import pyautogui
import webbrowser
import math
import time
import tkinter as tk
from threading import Thread

# ---------------- GLOBAL ----------------
running = False
mode = "Normal"

path_points = []
square_detected = False

# ---------------- GESTURE FUNCTION ----------------
def start_gesture():
    global running, mode, path_points, square_detected

    cap = cv2.VideoCapture(0)

    mpHands = mp.solutions.hands
    hands = mpHands.Hands(max_num_hands=1)
    mpDraw = mp.solutions.drawing_utils

    screen_w, screen_h = pyautogui.size()

    plocX, plocY = 0, 0
    smooth = 7

    prev_time = 0
    last_action_time = 0
    cooldown = 3   # increased for stability

    while running:
        success, img = cap.read()
        img = cv2.flip(img, 1)

        h, w, _ = img.shape
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        result = hands.process(imgRGB)

        landmarks = []
        current_time = time.time()

        # FPS
        fps = 1 / (current_time - prev_time + 0.0001)
        prev_time = current_time

        if result.multi_hand_landmarks:
            for handLms in result.multi_hand_landmarks:
                for id, lm in enumerate(handLms.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    landmarks.append((id, cx, cy))

                    # CURSOR MOVE
                    if id == 8:
                        screen_x = screen_w * lm.x
                        screen_y = screen_h * lm.y

                        if mode == "Gaming":
                            smooth = 3
                        elif mode == "Precision":
                            smooth = 10
                        else:
                            smooth = 7

                        clocX = plocX + (screen_x - plocX) / smooth
                        clocY = plocY + (screen_y - plocY) / smooth

                        pyautogui.moveTo(clocX, clocY)
                        plocX, plocY = clocX, clocY

                        cv2.circle(img, (cx, cy), 10, (255, 0, 255), cv2.FILLED)

                mpDraw.draw_landmarks(img, handLms, mpHands.HAND_CONNECTIONS)

        # ---------------- GESTURES ----------------
        if len(landmarks) >= 21:

            x_index, y_index = landmarks[8][1:]
            x_thumb, y_thumb = landmarks[4][1:]
            distance = math.hypot(x_thumb - x_index, y_thumb - y_index)

            # ---------------- SQUARE DETECTION ----------------

            # Track only when index finger is UP
            if landmarks[8][2] < landmarks[6][2]:
                path_points.append((x_index, y_index))
            else:
                path_points = []

            # Limit points
            if len(path_points) > 40:
                path_points.pop(0)

            # Draw path
            for i in range(1, len(path_points)):
                cv2.line(img, path_points[i-1], path_points[i], (0,255,255), 2)

            # Detect square
            if (len(path_points) >= 25 and not square_detected and 
                (current_time - last_action_time) > cooldown):

                directions = []

                for i in range(1, len(path_points)):
                    dx = path_points[i][0] - path_points[i-1][0]
                    dy = path_points[i][1] - path_points[i-1][1]

                    if abs(dx) > abs(dy):
                        directions.append("R" if dx > 0 else "L")
                    else:
                        directions.append("D" if dy > 0 else "U")

                # Remove duplicates
                filtered = []
                for d in directions:
                    if not filtered or filtered[-1] != d:
                        filtered.append(d)

                pattern = "".join(filtered)

                if ("RDLU" in pattern or "DLUR" in pattern or 
                    "LURD" in pattern or "ULDR" in pattern):

                    webbrowser.open("https://www.instagram.com")

                    square_detected = True
                    last_action_time = current_time

                    path_points = []   # CLEAR PATH (IMPORTANT)

            # Reset after cooldown
            if (current_time - last_action_time) > cooldown:
                square_detected = False

            # ---------------- OTHER CONTROLS ----------------

            # LEFT CLICK
            if landmarks[8][2] < landmarks[6][2]:
                pyautogui.click()

            # RIGHT CLICK (V sign)
            if landmarks[8][2] < landmarks[6][2] and landmarks[12][2] < landmarks[10][2]:
                pyautogui.rightClick()

            # PALM → YouTube
            palm = all(landmarks[i][2] < landmarks[i-2][2] for i in [8,12,16,20])
            if palm and (current_time - last_action_time) > cooldown:
                webbrowser.open("https://www.youtube.com")
                last_action_time = current_time

            # CHATGPT
            if distance < 25 and landmarks[12][2] < landmarks[10][2]:
                webbrowser.open("https://chat.openai.com")

            # SCROLL
            if landmarks[8][2] < landmarks[6][2] and landmarks[12][2] > landmarks[10][2]:
                pyautogui.scroll(20)
            elif landmarks[8][2] > landmarks[6][2]:
                pyautogui.scroll(-20)

            # DOUBLE CLICK
            if (landmarks[8][2] < landmarks[6][2] and 
                landmarks[12][2] < landmarks[10][2] and 
                landmarks[16][2] < landmarks[14][2]):
                pyautogui.doubleClick()

            # SCREENSHOT
            if landmarks[0][2] > h * 0.7:
                pyautogui.screenshot("screenshot.png")

        # Display
        cv2.putText(img, f"Mode: {mode}", (10,30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)

        cv2.putText(img, f"FPS: {int(fps)}", (10,70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

        cv2.imshow("JARVIS Control", img)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

# ---------------- GUI ----------------
def start_system():
    global running
    running = True
    Thread(target=start_gesture).start()

def stop_system():
    global running
    running = False

def set_mode(m):
    global mode
    mode = m

# ---------------- TKINTER UI ----------------
root = tk.Tk()
root.title("JARVIS Gesture Control")
root.geometry("400x300")

tk.Label(root, text="JARVIS CONTROL PANEL", font=("Arial", 16)).pack(pady=10)

tk.Button(root, text="Start", command=start_system, bg="green", fg="white").pack(pady=5)
tk.Button(root, text="Stop", command=stop_system, bg="red", fg="white").pack(pady=5)

tk.Label(root, text="Select Mode").pack(pady=10)

tk.Button(root, text="Normal", command=lambda: set_mode("Normal")).pack()
tk.Button(root, text="Gaming", command=lambda: set_mode("Gaming")).pack()
tk.Button(root, text="Precision", command=lambda: set_mode("Precision")).pack()

instructions = """
Gesture Controls:

 Index Finger -> Move Cursor
 V Sign -> Right Click
 Punch -> Open Instagram
 Two Fingers + Thumb -> Open ChatGPT
 Open Palm -> Open YouTube
"""

tk.Label(root, text=instructions, justify="left", font=("Arial", 10)).pack(pady=10)
root.mainloop()