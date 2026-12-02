import asyncio
import websockets
import cv2
import numpy as np
import base64
import subprocess
import os
import json

PORT = 8081

# Dynamically locate the adb.exe file in the same directory as this script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ADB_PATH = os.path.join(SCRIPT_DIR, 'adb.exe')

async def handle_unity(websocket):
    print("Unity Interface Connected via WebSocket!")
    
    async def stream_phone():
        try:
            while True:
                # 'exec-out' prevents Windows from corrupting the raw binary stream data
                pipe = subprocess.Popen(
                    [ADB_PATH, 'exec-out', 'screencap', '-p'],
                    stdout=subprocess.PIPE
                )
                image_bytes, _ = pipe.communicate()
                
                # Convert the raw byte array back into pixel blocks
                image_array = np.frombuffer(image_bytes, dtype=np.uint8)
                frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    # Compress the image slightly to maximize network speed over Wi-Fi
                    _, encoded_img = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 55])
                    
                    # Encode to Base64 string array matching the C# script requirements
                    b64_string = base64.b64encode(encoded_img).decode('utf-8')
                    await websocket.send(b64_string.encode('utf-8'))
                
                # Frame timing regulator matching a clean 30 FPS target
                await asyncio.sleep(0.03)
        except Exception as e:
            print(f"Streaming link stopped: {e}")

    # Launch the parallel screen tracking execution block
    stream_task = asyncio.create_task(stream_phone())

    # Listen for JSON control data frames incoming from Unity
    try:
        async for message in websocket:
            if isinstance(message, bytes):
                message = message.decode('utf-8')
            
            try:
                # Parse structural text inputs passed by Unity mouse handlers
                event_data = json.loads(message)
                
                if event_data.get("type") == "click":
                    x_pct = float(event_data.get("x", 0))
                    y_pct = float(event_data.get("y", 0))
                    
                    # Convert coordinates to match Samsung M31 hardware configuration (1080 x 2340)
                    actual_x = int(x_pct * 1080)
                    actual_y = int(y_pct * 2340)
                    
                    # Dispatch wireless input actions straight onto the phone hardware layout
                    subprocess.run([ADB_PATH, 'shell', 'input', 'tap', str(actual_x), str(actual_y)])
                    print(f"Wireless click executed on M31 at: ({actual_x}, {actual_y})")
            except json.JSONDecodeError:
                # Safety fallback configuration for raw comma strings
                if "," in message:
                    x_pct, y_pct = map(float, message.split(','))
                    subprocess.run([ADB_PATH, 'shell', 'input', 'tap', str(int(x_pct * 1080)), str(int(y_pct * 2340))])

    except Exception as e:
        print(f"Control connection interrupted: {e}")
    finally:
        stream_task.cancel()

async def main():
    print(f"WebSocket Server running on ws://127.0.0.1:{PORT}")
    async with websockets.serve(handle_unity, "127.0.0.1", PORT):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
