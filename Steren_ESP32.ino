// Steren_ESP32.ino
// Boton Steren (433 MHz) y sensor de vibracion SW-420 conectados a un ESP32.
// Cada evento manda una notificacion al celular (ntfy) y se registra en el servicio web.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <RCSwitch.h>

// ----- Datos que hay que cambiar -----
const char* WIFI_NOMBRE = "Jorgeeee";   // red de 2.4 GHz
const char* WIFI_CLAVE  = "gatojorge67";
const char* TEMA        = "los_quesitos_boton_steren_";      // el mismo tema de la app ntfy
const char* SERVIDOR    = "https://orange-disco-g4w7g767vv54h99rj-5004.app.github.dev";  // sin "/" al final

const unsigned long CODIGO_BOTON = 2347570;  // codigo del boton Steren

// ----- Pines -----
const int PIN_RF = 27;         // receptor RF (pasa por el divisor de voltaje)
const int PIN_VIBRACION = 26;  // salida DO del SW-420
const int PIN_LED = 2;         // LED azul del ESP32

RCSwitch receptor;

unsigned long ultimoBoton = 0;      // cuando se presiono el boton por ultima vez
unsigned long ultimaVibracion = 0;  // cuando se aviso la ultima vibracion
int estadoReposo;                   // lo que marca el sensor cuando no vibra


void parpadear(int veces, int tiempo) {
  for (int i = 0; i < veces; i++) {
    digitalWrite(PIN_LED, HIGH);
    delay(tiempo);
    digitalWrite(PIN_LED, LOW);
    delay(tiempo);
  }
}


// Manda la notificacion al celular. Regresa true si se envio.
bool enviarNotificacion(String titulo, String mensaje) {
  WiFiClientSecure conexion;
  conexion.setInsecure();

  HTTPClient http;
  http.begin(conexion, String("https://ntfy.sh/") + TEMA);
  http.addHeader("Title", titulo);
  int respuesta = http.POST(mensaje);
  http.end();

  Serial.println("Notificacion: " + String(respuesta));
  return respuesta == 200;
}


// Guarda el evento en el servicio web con un POST /eventos
void registrarEvento(String tipo, bool notificado) {
  WiFiClientSecure conexion;
  conexion.setInsecure();

  HTTPClient http;
  http.begin(conexion, String(SERVIDOR) + "/eventos");
  http.addHeader("Content-Type", "application/json");

  int codigo = 0;
  if (tipo == "boton") {
    codigo = CODIGO_BOTON;
  }

  String datos = "{\"tipo\":\"" + tipo + "\", \"dispositivo\":\"esp32-boton-steren\", \"codigo\":" +
                 String(codigo) + ", \"notificado\":" + (notificado ? "true" : "false") + "}";

  int respuesta = http.POST(datos);
  http.end();

  Serial.println("Registro en el servicio web: " + String(respuesta));
}


// Avisa al celular (hasta 3 intentos), registra el evento y prende el LED
void avisar(String tipo, String titulo, String mensaje) {
  digitalWrite(PIN_LED, HIGH);

  bool enviado = false;
  for (int intento = 1; intento <= 3; intento++) {
    enviado = enviarNotificacion(titulo, mensaje);
    if (enviado) {
      break;
    }
    delay(2000);
  }

  registrarEvento(tipo, enviado);
  digitalWrite(PIN_LED, LOW);

  if (enviado) {
    parpadear(1, 400);   // un parpadeo largo: todo bien
  } else {
    parpadear(6, 80);    // parpadeo rapido: fallo
  }
}


void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_VIBRACION, INPUT);

  // Conectarse al Wi-Fi
  WiFi.begin(WIFI_NOMBRE, WIFI_CLAVE);
  WiFi.setTxPower(WIFI_POWER_11dBm);   // menos consumo, evita reinicios por falta de corriente
  Serial.print("Conectando al Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(" conectado");

  receptor.enableReceive(digitalPinToInterrupt(PIN_RF));
  estadoReposo = digitalRead(PIN_VIBRACION);

  parpadear(3, 150);   // tres parpadeos: listo
  Serial.println("Listo. Presiona el boton o mueve el sensor.");
}


void loop() {
  // Boton Steren: el boton repite su senal varias veces,
  // asi que se ignora lo que llegue en los 2 segundos siguientes.
  if (receptor.available()) {
    unsigned long codigo = receptor.getReceivedValue();
    receptor.resetAvailable();

    if (codigo == CODIGO_BOTON && millis() - ultimoBoton > 2000) {
      Serial.println("Boton presionado");
      avisar("boton", "Boton Steren", "Presionaron el boton Steren");
      ultimoBoton = millis();
      receptor.resetAvailable();
    }
  }

  // Sensor de vibracion: maximo un aviso cada 10 segundos
  if (digitalRead(PIN_VIBRACION) != estadoReposo && millis() - ultimaVibracion > 10000) {
    Serial.println("Vibracion detectada");
    avisar("vibracion", "Vibracion detectada", "Se detecto vibracion en el sensor");
    ultimaVibracion = millis();
  }
}
