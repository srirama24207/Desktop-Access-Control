import base64
import io
import json
import threading
import time
from PIL import ImageGrab
import pyautogui
from websocket_server import WebsocketServer

# Disable PyAutoGUI delay for instant clicks
pyautogui.PAUSE = 0.01

def new_client(client, server):
    print(f"Client connected: {client['id']}")
    threading.Thread(target=stream_screen, args=(client, server), daemon=True).start()

def message_received(client, server, message):
    try:
        data = json.loads(message)
        if data.get("type") == "click":
            # Map normalized UV coordinates (0.0 - 1.0) to screen pixel coordinates
            screen_w, screen_h = pyautogui.size()
            x = int(data["u"] * screen_w)
            y = int((1.0 - data["v"]) * screen_h)  # Invert V for screen space
            
            pyautogui.click(x, y)
            print(f"Click registered at pixel: ({x}, {y})")
    except Exception as e:
        print("Error handling message:", e)

def stream_screen(client, server):
    while True:
        try:
            # Capture laptop screen and downscale for smooth stream speed
            img = ImageGrab.grab()
            img = img.resize((960, 540))
            
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=50)
            
            # Encode frame to base64
            base64_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
            server.send_message(client, base64_str)
            time.sleep(0.04)  # ~25 FPS target
        except Exception as e:
            print("Stream ended:", e)
            break

server = WebsocketServer(host='127.0.0.1', port=8081)
server.set_fn_new_client(new_client)
server.set_fn_message_received(message_received)

print("Starting server on ws://127.0.0.1:8081...")
server.run_forever()