// Gesture-Controlled Device ESP32 firmware (Arduino ESP32 core).
#include <WiFi.h>
#include <WebServer.h>

// ===== User configuration =====
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const int DEVICE_1_RELAY_PIN = 2;
const int DEVICE_2_RELAY_PIN = 4;
// Set true for relay boards that energize when their input is LOW.
const bool RELAY_ACTIVE_LOW = false;
// ==============================

WebServer server(80);
bool device1On = false;
bool device2On = false;

void applyDeviceState(int relayPin, bool on) {
  const int activeLevel = RELAY_ACTIVE_LOW ? LOW : HIGH;
  const int inactiveLevel = RELAY_ACTIVE_LOW ? HIGH : LOW;
  digitalWrite(relayPin, on ? activeLevel : inactiveLevel);
}

void setDevice(int deviceId, bool on) {
  if (deviceId == 1) {
    device1On = on;
    applyDeviceState(DEVICE_1_RELAY_PIN, on);
  } else if (deviceId == 2) {
    device2On = on;
    applyDeviceState(DEVICE_2_RELAY_PIN, on);
  }
}

String stateName(bool isOn) { return isOn ? "ON" : "OFF"; }

void sendState() {
  String body = "{\"status\":\"success\",\"device1\":\"";
  body += stateName(device1On);
  body += "\",\"device2\":\"";
  body += stateName(device2On);
  body += "\"}";
  server.send(200, "application/json", body);
}

void setup() {
  Serial.begin(115200);
  pinMode(DEVICE_1_RELAY_PIN, OUTPUT);
  pinMode(DEVICE_2_RELAY_PIN, OUTPUT);
  setDevice(1, false);  // Start safely OFF.
  setDevice(2, false);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Connected. ESP32 IP address: ");
  Serial.println(WiFi.localIP());

  // Legacy routes control Device 1; device-specific routes control either output.
  server.on("/on", HTTP_GET, []() { setDevice(1, true); sendState(); });
  server.on("/off", HTTP_GET, []() { setDevice(1, false); sendState(); });
  server.on("/device/1/on", HTTP_GET, []() { setDevice(1, true); sendState(); });
  server.on("/device/1/off", HTTP_GET, []() { setDevice(1, false); sendState(); });
  server.on("/device/2/on", HTTP_GET, []() { setDevice(2, true); sendState(); });
  server.on("/device/2/off", HTTP_GET, []() { setDevice(2, false); sendState(); });
  server.on("/status", HTTP_GET, []() { sendState(); });
  server.onNotFound([]() { server.send(404, "application/json", "{\"status\":\"error\",\"message\":\"Not found\"}"); });
  server.begin();
  Serial.println("HTTP server started");
}

void loop() {
  server.handleClient();
}

