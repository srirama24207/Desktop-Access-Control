using UnityEngine;
using NativeWebSocket;
using System;

public class ARRemoteDesktop : MonoBehaviour
{
    private WebSocket websocket;
    private Texture2D screenTexture;
    private Material quadMaterial;

    async void Start()
    {
        screenTexture = new Texture2D(2, 2);
        quadMaterial = GetComponent<Renderer>().material;
        quadMaterial.mainTexture = screenTexture;

        websocket = new WebSocket("ws://127.0.0.1:8081");

        websocket.OnMessage += (bytes) =>
        {
            string base64Image = System.Text.Encoding.UTF8.GetString(bytes);
            byte[] imageBytes = Convert.FromBase64String(base64Image);
            screenTexture.LoadImage(imageBytes);
        };

        await websocket.Connect();
    }

    void Update()
    {
#if !UNITY_WEBGL
        if (websocket != null)
        {
            websocket.DispatchMessageQueue();
        }
#endif

        if (Input.GetMouseButtonDown(0))
        {
            Ray ray = Camera.main.ScreenPointToRay(Input.mousePosition);
            if (Physics.Raycast(ray, out RaycastHit hit))
            {
                if (hit.transform == transform)
                {
                    Vector2 uv = hit.textureCoord;
                    SendClick(uv.x, uv.y);
                }
            }
        }
    }

    async void SendClick(float u, float v)
    {
        if (websocket.State == WebSocketState.Open)
        {
            string json = $"{{\"type\":\"click\", \"u\":{u.ToString("F3")}, \"v\":{v.ToString("F3")}}}";
            await websocket.SendText(json);
        }
    }

    private async void OnApplicationQuit()
    {
        if (websocket != null)
        {
            await websocket.Close();
        }
    }
}