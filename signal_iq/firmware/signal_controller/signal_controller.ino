// Signal-IQ intersection controller for Arduino Uno.
//
// The edge PC decides; this board makes it safe.
//   PC -> board : "L,GRRR\n"   desired light per approach N,E,S,W (sent every second)
//   board -> PC : "S,GRRR,N\n" lights actually shown + N normal / F fallback / X fault
//
// Safety rules enforced here regardless of what the PC sends:
//   * never more than one approach non-red (conflicting command -> all red, flag X)
//   * green always ends with YELLOW_MS of yellow
//   * a new green only after every other approach has been red for ALLRED_MS
//   * no command for WATCHDOG_MS -> autonomous fixed-time cycle (flag F)
//
// Wiring: approach i uses pins RED=2+3i, YELLOW=3+3i, GREEN=4+3i (pins 2-13), each LED
// through a 220-330 ohm resistor to GND.

const uint8_t PINS[4][3] = {{2, 3, 4}, {5, 6, 7}, {8, 9, 10}, {11, 12, 13}};  // R, Y, G
const unsigned long YELLOW_MS = 3000;
const unsigned long ALLRED_MS = 1000;
const unsigned long WATCHDOG_MS = 5000;
const unsigned long FALLBACK_GREEN_MS = 15000;
const unsigned long STATUS_EVERY_MS = 500;

enum Colour : uint8_t { RED, YELLOW, GREEN };

Colour actual[4] = {RED, RED, RED, RED};
Colour desired[4] = {RED, RED, RED, RED};
unsigned long yellowSince[4] = {0, 0, 0, 0};
unsigned long redSince[4] = {0, 0, 0, 0};
unsigned long lastCommand = 0;
unsigned long fallbackStart = 0;
unsigned long lastStatus = 0;
bool fallback = true;
bool fault = false;

char line[16];
uint8_t lineLen = 0;

Colour parseColour(char c, bool &ok) {
  if (c == 'G') return GREEN;
  if (c == 'Y') return YELLOW;
  if (c == 'R') return RED;
  ok = false;
  return RED;
}

char colourChar(Colour c) {
  return c == GREEN ? 'G' : (c == YELLOW ? 'Y' : 'R');
}

void handleLine(unsigned long now) {
  if (lineLen != 6 || line[0] != 'L' || line[1] != ',') return;
  bool ok = true;
  Colour parsed[4];
  uint8_t nonRed = 0;
  for (uint8_t i = 0; i < 4; i++) {
    parsed[i] = parseColour(line[2 + i], ok);
    if (parsed[i] != RED) nonRed++;
  }
  if (!ok) return;

  lastCommand = now;
  fallback = false;
  if (nonRed > 1) {
    fault = true;
    for (uint8_t i = 0; i < 4; i++) desired[i] = RED;
  } else {
    fault = false;
    for (uint8_t i = 0; i < 4; i++) desired[i] = parsed[i];
  }
}

void readSerial(unsigned long now) {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      handleLine(now);
      lineLen = 0;
    } else if (lineLen < sizeof(line) - 1) {
      line[lineLen++] = c;
    } else {
      lineLen = 0;  // overlong garbage: drop it
    }
  }
}

void fallbackPlan(unsigned long now) {
  unsigned long slot = FALLBACK_GREEN_MS + YELLOW_MS + ALLRED_MS;
  unsigned long t = now - fallbackStart;
  uint8_t approach = (t / slot) % 4;
  bool inGreen = (t % slot) < FALLBACK_GREEN_MS;
  for (uint8_t i = 0; i < 4; i++) desired[i] = (i == approach && inGreen) ? GREEN : RED;
}

void enforce(unsigned long now) {
  // End greens / yellows first.
  for (uint8_t i = 0; i < 4; i++) {
    if (actual[i] == GREEN && desired[i] != GREEN) {
      actual[i] = YELLOW;
      yellowSince[i] = now;
    } else if (actual[i] == YELLOW && now - yellowSince[i] >= YELLOW_MS) {
      actual[i] = RED;
      redSince[i] = now;
    }
  }
  // Then grant at most one green, only after a full all-red interval.
  for (uint8_t i = 0; i < 4; i++) {
    if (desired[i] != GREEN || actual[i] != RED) continue;
    bool clear = true;
    for (uint8_t j = 0; j < 4; j++) {
      if (j == i) continue;
      if (actual[j] != RED || now - redSince[j] < ALLRED_MS) clear = false;
    }
    if (clear) actual[i] = GREEN;
    break;
  }
}

void writeLights() {
  for (uint8_t i = 0; i < 4; i++) {
    digitalWrite(PINS[i][0], actual[i] == RED ? HIGH : LOW);
    digitalWrite(PINS[i][1], actual[i] == YELLOW ? HIGH : LOW);
    digitalWrite(PINS[i][2], actual[i] == GREEN ? HIGH : LOW);
  }
}

void sendStatus() {
  Serial.print("S,");
  for (uint8_t i = 0; i < 4; i++) Serial.print(colourChar(actual[i]));
  Serial.print(',');
  Serial.println(fault ? 'X' : (fallback ? 'F' : 'N'));
}

void setup() {
  for (uint8_t i = 0; i < 4; i++)
    for (uint8_t k = 0; k < 3; k++) pinMode(PINS[i][k], OUTPUT);
  Serial.begin(115200);
  writeLights();
}

void loop() {
  unsigned long now = millis();
  unsigned long previousCommand = lastCommand;
  readSerial(now);

  if (!fallback && now - lastCommand > WATCHDOG_MS) {
    fallback = true;
    fault = false;
    fallbackStart = now;
  }
  if (fallback) fallbackPlan(now);

  enforce(now);
  writeLights();

  if (lastCommand != previousCommand || now - lastStatus >= STATUS_EVERY_MS) {
    sendStatus();
    lastStatus = now;
  }
}
