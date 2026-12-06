#include <Arduino.h>
#include <WiFi.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "esp_wifi.h"
#include "esp_event.h"

// Wi-Fi credentials. Never commit real credentials.
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

static const uint32_t SERIAL_BAUD = 115200;
static const size_t MAX_CSI_VALUES = 512;

struct CsiPacket {
  uint32_t timestamp_ms;
  int8_t rssi;
  uint8_t channel;
  uint8_t data_rate;
  uint16_t csi_len;
  int16_t values[MAX_CSI_VALUES];
};

static QueueHandle_t csiQueue = nullptr;
static unsigned long lastReconnectAttempt = 0;
static bool csiEnabled = false;

#if defined(ESP_IDF_VERSION_MAJOR) && ESP_IDF_VERSION_MAJOR >= 5
  #define CSI_API_AVAILABLE 1
#elif __has_include("esp_wifi_types.h")
  #define CSI_API_AVAILABLE 1
#else
  #define CSI_API_AVAILABLE 0
#endif

#if CSI_API_AVAILABLE
static void IRAM_ATTR csiReceiveCallback(void* ctx, wifi_csi_info_t* info) {
  if (info == nullptr || info->buf == nullptr || info->len <= 0) {
    return;
  }

  CsiPacket packet = {};
  packet.timestamp_ms = static_cast<uint32_t>(millis());
  packet.rssi = info->rx_ctrl.rssi;
  packet.channel = info->rx_ctrl.channel;
  packet.data_rate = info->rx_ctrl.rate;
  packet.csi_len = static_cast<uint16_t>(info->len);

  const size_t copyLen = (info->len < MAX_CSI_VALUES) ? info->len : MAX_CSI_VALUES;
  for (size_t i = 0; i < copyLen; i++) {
    packet.values[i] = static_cast<int8_t>(info->buf[i]);
  }

  if (csiQueue != nullptr) {
    xQueueSend(csiQueue, &packet, 0);
  }
}
#endif

static void configureCsi() {
#if CSI_API_AVAILABLE
  wifi_csi_config_t config = {};
  config.lltf_en = true;
  config.htltf_en = true;
  config.stbc_htltf2_en = true;
  config.ltf_merge_en = true;
  config.channel_filter_en = false;
  config.manuf_data_en = false;
  config.manu_scale = false;

  esp_err_t err = esp_wifi_set_csi_config(&config);
  if (err != ESP_OK) {
    Serial.printf("DEBUG,CSI_CONFIG_FAILED,0x%X\n", err);
    return;
  }

  err = esp_wifi_set_csi_rx_cb(csiReceiveCallback, nullptr);
  if (err != ESP_OK) {
    Serial.printf("DEBUG,CSI_CALLBACK_FAILED,0x%X\n", err);
    return;
  }

  err = esp_wifi_set_csi(true);
  if (err == ESP_OK) {
    csiEnabled = true;
    Serial.println("DEBUG,CSI_ENABLED");
  } else {
    Serial.printf("DEBUG,CSI_ENABLE_FAILED,0x%X\n", err);
  }
#else
  Serial.println("DEBUG,CSI_API_UNAVAILABLE");
#endif
}

static void startWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.printf("DEBUG,CONNECTING,%s\n", WIFI_SSID);
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(1000);
  Serial.println("DEBUG,FIRMWARE_START,ESP32_DEVKIT_V1");

  csiQueue = xQueueCreate(32, sizeof(CsiPacket));
  if (csiQueue == nullptr) {
    Serial.println("DEBUG,QUEUE_CREATE_FAILED");
  }

  startWiFi();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    if (millis() - lastReconnectAttempt > 5000) {
      lastReconnectAttempt = millis();
      Serial.println("DEBUG,WIFI_DISCONNECTED");
      startWiFi();
    }
  } else {
    static bool wasConnected = false;
    if (!wasConnected) {
      Serial.printf("DEBUG,WIFI_CONNECTED,IP=%s,RSSI=%d,CH=%d\n",
                    WiFi.localIP().toString().c_str(),
                    WiFi.RSSI(),
                    WiFi.channel());
      configureCsi();
      wasConnected = true;
    }
  }

  CsiPacket packet;
  if (csiQueue != nullptr && xQueueReceive(csiQueue, &packet, 0) == pdTRUE) {
    Serial.print("CSI");
    Serial.print(',');
    Serial.print(packet.timestamp_ms);
    Serial.print(',');
    Serial.print(packet.rssi);
    Serial.print(',');
    Serial.print(packet.channel);
    Serial.print(',');
    Serial.print(packet.data_rate);
    Serial.print(',');
    Serial.print(packet.csi_len);
    Serial.print(',');

    for (uint16_t i = 0; i < packet.csi_len && i < MAX_CSI_VALUES; i++) {
      if (i > 0) Serial.print(',');
      Serial.print(packet.values[i]);
    }
    Serial.println();
  }
}
