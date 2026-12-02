/*
  Radar Room Position Tracker — Arduino PIR reader
  PIR OUT pins: D2, D3, D4, D5
  Serial protocol: one JSON object per line at 115200 baud.
*/
const byte PIR_PINS[] = {2, 3, 4, 5};
const byte ZONE_COUNT = sizeof(PIR_PINS) / sizeof(PIR_PINS[0]);
const unsigned long REPORT_INTERVAL_MS = 150;

void setup() {
  Serial.begin(115200);
  for (byte i = 0; i < ZONE_COUNT; i++) {
    pinMode(PIR_PINS[i], INPUT);
  }
  delay(500);
  Serial.println("{\"device\":\"radar-arduino\",\"ready\":true}");
}

void loop() {
  static unsigned long lastReport = 0;
  const unsigned long now = millis();
  if (now - lastReport < REPORT_INTERVAL_MS) return;
  lastReport = now;

  Serial.print("{\"pir\":[");
  for (byte i = 0; i < ZONE_COUNT; i++) {
    if (i) Serial.print(',');
    Serial.print(digitalRead(PIR_PINS[i]) == HIGH ? "true" : "false");
  }
  Serial.println("]}");
}
